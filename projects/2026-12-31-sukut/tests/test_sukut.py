import csv
import io
import random
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

from sukut.audio import demo, process
from sukut.detect import Settings, segments


def recording(data, channels=1, width=2, rate=8000):
    stream = io.BytesIO()
    with wave.open(stream, "wb") as out:
        out.setparams((channels, width, rate, 0, "NONE", ""))
        out.writeframes(data)
    stream.seek(0)
    return stream


def pcm(value, length):
    return struct.pack("<h", value) * length


class DetectionTests(unittest.TestCase):
    def test_sample(self):
        stream = io.BytesIO()
        demo(stream)
        self.assertEqual(process(stream, Settings()),
                         (16000, [(3840, 21760), (38080, 51200)]))
        stream.seek(0)
        self.assertEqual(len(process(stream, Settings(pause=100, pad=20))[1]), 3)

    def test_exact_pause_and_touching_padding(self):
        blocks = [(160, True), (400, False), (150, True)]
        self.assertEqual(segments(blocks, 1000, Settings(pad=200)), [(0, 360), (360, 710)])
        blocks[1] = (399, False)
        self.assertEqual(segments(blocks, 1000, Settings()), [(0, 709)])

    def test_minimum_ignores_internal_silence(self):
        blocks = [(70, True), (300, False), (79, True)]
        self.assertEqual(segments(blocks, 1000, Settings()), [])
        blocks.append((1, True))
        self.assertEqual(segments(blocks, 1000, Settings()), [(0, 450)])

    def test_empty_and_silent(self):
        for data in (b"", pcm(0, 3200)):
            self.assertEqual(process(recording(data), Settings())[1], [])

    def test_partial_final_block(self):
        self.assertEqual(process(recording(pcm(-32768, 1201)), Settings(db=0))[1], [(0, 1201)])

    def test_stereo_never_cancels(self):
        for left, right in [(0, 600), (600, 0), (600, -600)]:
            data = struct.pack("<hh", left, right) * 1200
            self.assertEqual(process(recording(data, channels=2), Settings())[1], [(0, 1200)])

    def test_level(self):
        self.assertEqual(process(recording(pcm(500, 2000)), Settings())[1], [])
        self.assertEqual(process(recording(pcm(600, 2000)), Settings())[1], [(0, 2000)])

    def test_invalid_options(self):
        for args in [dict(db=float("nan")), dict(db=1), dict(db=-91), dict(minimum=0),
                     dict(pad=-1), dict(pad=201), dict(pause=0), dict(minimum=1.2)]:
            with self.assertRaises(ValueError):
                Settings(**args)

    def test_unsupported_audio_and_truncation(self):
        for params in [dict(channels=3), dict(width=1), dict(rate=4000)]:
            with self.assertRaises(ValueError):
                process(recording(bytes(2400), **params), Settings())
        broken = recording(pcm(3000, 2400)).getvalue()[:-6]
        with self.assertRaisesRegex(ValueError, "to‘liq"):
            process(io.BytesIO(broken), Settings())

    def test_500_random_timelines_against_frame_reference(self):
        rng = random.Random(31)
        for _ in range(500):
            pause = rng.randint(10, 60)
            pad = rng.randint(0, pause // 2)
            minimum = rng.randint(1, 90)
            opts = Settings(pause=pause, minimum=minimum, pad=pad)
            blocks = [(rng.randint(1, 30), rng.choice([True, False])) for _ in range(40)]
            values = [flag for length, flag in blocks for _ in range(length)]
            groups = []
            for i, flag in enumerate(values):
                if flag:
                    if not groups or i - groups[-1][-1] - 1 >= pause:
                        groups.append([])
                    groups[-1].append(i)
            expected = [(max(0, g[0] - pad), min(len(values), g[-1] + 1 + pad))
                        for g in groups if len(g) >= minimum]
            self.assertEqual(segments(blocks, 1000, opts), expected)


class ExportTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.src = Path(folder.name) / "signal.wav"
        self.dst = self.src.with_name("clips")

    def cli(self, *args, status=0):
        result = subprocess.run([sys.executable, "-m", "sukut", *args],
                                cwd=Path(__file__).resolve().parents[1],
                                capture_output=True, text=True, encoding="utf-8", timeout=15)
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout

    def test_every_exported_stereo_frame_and_index(self):
        data = bytes(4410 * 4) + struct.pack("<hh", 4400, -4400) * 71000
        data += bytes(22050 * 4) + struct.pack("<hh", 8000, 0) * 9000
        original = recording(data, channels=2, rate=44100).getvalue()
        self.src.write_bytes(original)
        self.cli(self.src, "-o", self.dst)
        self.assertEqual(original, self.src.read_bytes())
        with (self.dst / "index.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 2)
        for row in rows:
            start, end = int(row["start_frame"]), int(row["end_frame"])
            with wave.open(str(self.dst / row["file"]), "rb") as clip:
                self.assertEqual(clip.getparams()[:4], (2, 2, 44100, end - start))
                self.assertEqual(clip.readframes(clip.getnframes()), data[start*4:end*4])
                self.assertEqual(row["start_s"], f"{start / 44100:.6f}")
                self.assertEqual(row["end_s"], f"{end / 44100:.6f}")
                self.assertAlmostEqual(float(row["duration_s"]), (end - start) / 44100, places=5)

    def test_sample_and_no_overwrite(self):
        self.assertIn("2 ta bo‘lak", self.cli())
        self.cli("-o", self.dst)
        original = {p.name: p.read_bytes() for p in self.dst.iterdir()}
        self.assertEqual(set(original), {"index.csv", "part_0001.wav", "part_0002.wav"})
        self.cli("-o", self.dst, status=2)
        self.assertEqual(original, {p.name: p.read_bytes() for p in self.dst.iterdir()})

    def test_invalid_input_does_not_create_directory(self):
        self.src.write_bytes(b"not wave")
        self.cli(self.src, "-o", self.dst, status=2)
        self.cli("--pause", "50", "-o", self.dst, status=2)
        self.assertFalse(self.dst.exists())

    def test_chunk_exceeds_riff_container(self):
        self.src.write_bytes(b"RIFF" + struct.pack("<I", 12) + b"WAVEJUNK" + struct.pack("<I", 10000))
        self.cli(self.src, "-o", self.dst, status=2)
        self.assertFalse(self.dst.exists())

    def test_silence_does_not_create_files(self):
        self.src.write_bytes(recording(bytes(16000)).getvalue())
        self.cli(self.src, "-o", self.dst)
        self.assertFalse(self.dst.exists())


if __name__ == "__main__":
    unittest.main()
