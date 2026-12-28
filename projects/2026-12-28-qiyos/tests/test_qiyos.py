import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from functools import lru_cache
from pathlib import Path

from qiyos.report import SAMPLE, evaluate
from qiyos.words import align, words


@lru_cache(None)
def distance(x, y):
    """Reference implementation over short tuples, starting at the first word."""
    if not x or not y:
        return len(x) + len(y)
    return min(1 + distance(x[1:], y), 1 + distance(x, y[1:]),
               (x[0] != y[0]) + distance(x[1:], y[1:]))


class WordTests(unittest.TestCase):
    def test_apostrophes_and_case(self):
        for mark in "'‘’ʻʼ`´‛＇":
            self.assertEqual(words(f"O{mark}quv, TOG{mark}! ma{mark}no"),
                             ["o'quv", "tog'", "ma'no"])
        self.assertNotEqual(words("ot"), words("o‘t"))

    def test_scripts(self):
        self.assertEqual(words("ЎҚУВ — зали... 42!"), ["ўқув", "зали", "42"])
        self.assertNotEqual(words("сув"), words("suv"))

    def test_edits_and_positions(self):
        edits = align(words("bir ikki uch to‘rt"), words("bir uch besh"))
        self.assertEqual([(e["kind"], e["ref_index"], e["hyp_index"]) for e in edits],
                         [("D", 2, None), ("S", 4, 3)])
        self.assertEqual(align([], ["ovoz"])[0]["kind"], "I")
        self.assertEqual(align([], []), [])

    def test_tie_break(self):
        self.assertEqual(align(["a", "a"], ["a"])[0]["ref_index"], 1)
        self.assertEqual([e["kind"] for e in align(["a", "b"], ["b", "a"])], ["S", "S"])

    def test_max_length(self):
        full = words("salom " * 500)
        self.assertEqual(len(align(full, full)), 0)
        with self.assertRaises(ValueError):
            words("salom " * 501)

    def test_all_3969_short_pairs(self):
        samples = [s for n in range(6) for s in itertools.product(("a", "b"), repeat=n)]
        for x, y in itertools.product(samples, repeat=2):
            edits = align(x, y)
            self.assertEqual(len(edits), distance(x, y))
            i = j = 0
            for e in edits:
                # The untouched words between edits must match in both sequences.
                offset = e["ref_index"] - 1 - i if e["ref_index"] else e["hyp_index"] - 1 - j
                self.assertGreaterEqual(offset, 0)
                self.assertEqual(x[i:i+offset], y[j:j+offset])
                i += offset
                j += offset
                if e["kind"] != "I":
                    self.assertEqual((e["ref_index"], e["expected"]), (i + 1, x[i]))
                    i += 1
                if e["kind"] != "D":
                    self.assertEqual((e["hyp_index"], e["actual"]), (j + 1, y[j]))
                    j += 1
            self.assertEqual(x[i:], y[j:])


class ReportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name) / "input.csv"
        self.dest = self.src.with_suffix(".json")

    def data(self, text):
        self.src.write_text("id,reference,model_a,model_b\n" + text, encoding="utf-8-sig")
        return evaluate(self.src)

    def cli(self, *args, status=0):
        p = subprocess.run([sys.executable, "-m", "qiyos", *args],
                           cwd=SAMPLE.parent, text=True, encoding="utf-8",
                           capture_output=True, timeout=10)
        self.assertEqual(p.returncode, status, p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p.stdout

    def test_sample(self):
        r = evaluate(SAMPLE)
        self.assertEqual(r["reference_words"], 15)
        self.assertEqual(r["models"]["model_a"],
                         {"S": 1, "D": 1, "I": 2, "errors": 4, "wer": 4/15})
        self.assertEqual(r["models"]["model_b"]["wer"], 1/15)
        self.assertEqual(r["wins_by_errors"], {"model_a": 1, "model_b": 4, "tie": 0})

    def test_corpus_weighting_and_multiline(self):
        r = self.data('x,"bir ikki\nuch",bir ikki uch,\n\ny,bir,,bir\n')
        self.assertEqual(r["models"]["model_a"]["wer"], 0.25)
        self.assertEqual(r["models"]["model_b"]["wer"], 0.75)

    def test_silence(self):
        r = self.data("x,,salom,\ny,,,")
        self.assertIsNone(r["models"]["model_a"]["wer"])
        self.assertEqual(r["models"]["model_a"]["I"], 1)
        self.assertEqual(r["wins_by_errors"]["tie"], 1)
        self.assertIn("aniqlanmaydi", self.cli(self.src))

    def test_wer_above_one(self):
        r = self.data("x,a,a b c d,a")
        self.assertEqual(r["models"]["model_a"]["wer"], 3)

    def test_invalid_rows(self):
        for raw in ["", "x,a,b", "x,a,b,c,d", "x,a,b,c\nx,y,z,r", ",a,b,c", "=x,a,b,c"]:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.data(raw)

    def test_cli_and_json(self):
        self.assertIn("26.67%", self.cli())
        self.cli(SAMPLE, "-o", self.dest)
        self.assertEqual(json.loads(self.dest.read_text(encoding="utf-8")), evaluate(SAMPLE))

    def test_no_overwrite(self):
        self.src.write_bytes(SAMPLE.read_bytes())
        self.cli(self.src, "-o", self.src, status=2)
        self.assertEqual(self.src.read_bytes(), SAMPLE.read_bytes())

    def test_bad_files_create_no_output(self):
        for data in [b"\xff", b"id,text\n", b'id,reference,model_a,model_b\n"abc']:
            self.src.write_bytes(data)
            self.cli(self.src, "-o", self.dest, status=2)
            self.assertFalse(self.dest.exists())


if __name__ == "__main__":
    unittest.main()
