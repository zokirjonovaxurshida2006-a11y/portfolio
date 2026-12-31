"""Synthetic test fixture and lossless PCM export."""

import csv
import random
import struct
import wave
from pathlib import Path

from .detect import scan


def demo(stream):
    """Produce a repeatable test signal in memory without external recordings."""
    rng = random.Random(31)
    with wave.open(stream, "wb") as out:
        out.setparams((1, 2, 16000, 0, "NONE", ""))
        for ms, level in [(300, 0), (500, 6000), (120, 0), (380, 6000),
                          (600, 0), (40, 6000), (500, 0), (700, 4200), (300, 0)]:
            n = ms * 16
            data = (struct.pack("<h", rng.randint(-level, level)) for _ in range(n))
            out.writeframes(b"".join(data))
    stream.seek(0)


def export(source, spans, directory):
    rate = source.getframerate()
    width = source.getnchannels() * 2
    directory = Path(directory)
    directory.mkdir(exist_ok=False)
    with (directory / "index.csv").open("x", encoding="utf-8", newline="") as index:
        writer = csv.writer(index)
        writer.writerow(["file", "start_frame", "end_frame", "start_s", "end_s", "duration_s"])
        for i, (start, end) in enumerate(spans, 1):
            name = f"part_{i:04d}.wav"
            source.setpos(start)
            with (directory / name).open("xb") as raw, wave.open(raw, "wb") as clip:
                clip.setparams((source.getnchannels(), 2, rate, end - start, "NONE", ""))
                left = end - start
                while left:
                    size = min(left, 65536)
                    data = source.readframes(size)
                    if len(data) != size * width:
                        raise ValueError("Yozuvni qayta o‘qib bo‘lmadi.")
                    clip.writeframesraw(data)
                    left -= size
            writer.writerow([name, start, end, f"{start/rate:.6f}",
                             f"{end/rate:.6f}", f"{(end-start)/rate:.6f}"])


def process(stream, settings, directory=None):
    with wave.open(stream, "rb") as source:
        spans = scan(source, settings)
        if directory is not None and spans:
            export(source, spans, directory)
        return source.getframerate(), spans
