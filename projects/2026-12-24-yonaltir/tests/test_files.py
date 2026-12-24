import csv
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from yonaltir.files import DATA, OUTPUT, batch, evaluate, load_router, report, rows


class FileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = load_router()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name) / "input.csv"
        self.dest = self.src.with_name("output.csv")

    def write(self, raw):
        self.src.write_text(raw, encoding="utf-8")

    def cli(self, *args, expected=0):
        p = subprocess.run([sys.executable, "-m", "yonaltir", *args],
                           cwd=DATA.parent, text=True, encoding="utf-8",
                           capture_output=True, timeout=15)
        self.assertEqual(p.returncode, expected, p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p

    def test_demo_single_and_evaluate(self):
        self.assertIn("Tavsiya 5", self.cli("demo").stdout)
        self.assertIn("texnik", self.cli("bitta", "Паролимни унутдим").stdout)
        self.assertIn("29/36", self.cli("bahola").stdout)

    def test_csv_roundtrip_no_message_in_export(self):
        self.write('\ufeffid,matn\r\nX-1,"Salom,\nkitob"\r\n\r\nX_2,\r\n')
        self.cli("navbat", self.src, "-o", self.dest)
        with self.dest.open(encoding="utf-8", newline="") as stream:
            data = list(csv.reader(stream))
        self.assertEqual(tuple(data[0]), OUTPUT)
        self.assertEqual([r[0] for r in data[1:]], ["X-1", "X_2"])
        self.assertEqual(data[2][1], "tekshiruv")
        self.assertNotIn("Salom", self.dest.read_text(encoding="utf-8"))

    def test_no_overwrite(self):
        self.write("id,matn\nS1,kitob\n")
        original = self.src.read_bytes()
        self.cli("navbat", self.src, "-o", self.src, expected=2)
        self.assertEqual(original, self.src.read_bytes())
        self.dest.write_bytes(b"unchanged")
        self.cli("navbat", self.src, "-o", self.dest, expected=2)
        self.assertEqual(self.dest.read_bytes(), b"unchanged")

    def test_bad_last_row_leaves_no_output(self):
        self.write("id,matn\nX,kitob\nX,kontrakt\n")
        p = self.cli("navbat", self.src, "-o", self.dest, expected=2)
        self.assertIn("takrorlandi", p.stderr)
        self.assertFalse(self.dest.exists())

    def test_invalid_csv(self):
        for text in ("", "id,matn\n", "matn,id\nab,c", "id,matn\n,so‘z",
                     "id,matn\nA", "id,matn\nA,B,C", "id,matn\n=1+1,kitob",
                     "id,matn\nA,a\x00", "id,matn\nA," + "a" * 2001):
            self.write(text)
            with self.assertRaises(ValueError):
                batch(self.model, self.src)

    def test_broken_encoding_and_quoting(self):
        for content in (b"id,matn\nA,\xff", b'id,matn\nA,"open'):
            self.src.write_bytes(content)
            self.cli("navbat", self.src, "-o", self.dest, expected=2)
            self.assertFalse(self.dest.exists())

    def test_length_bound(self):
        self.write("id,matn\nx," + "a"*2000)
        self.assertEqual(len(rows(self.src, "id")[0][1]), 2000)
        self.cli("bitta", "a"*2001, expected=2)

    def test_custom_train(self):
        self.write("bolim,matn\nmeva,olma\nsabzavot,piyoz\n")
        out = self.cli("--train", self.src, "bitta", "Пиёз").stdout
        self.assertIn("sabzavot (tavsiya)", out)

    def test_reject_test_leakage_duplicates_unknown_labels(self):
        for data in ("texnik,Унутдим паролимни HEMIS!",
                     "oquv,Yangi savol\noquv,Савол янги",
                     "noma_lum,Boshqa savol"):
            self.write("bolim,matn\n" + data)
            with self.assertRaises(ValueError):
                evaluate(self.model, self.src)

    def test_all_review_summary(self):
        result = report(Counter({("texnik", "tekshiruv"): 2, ("tekshiruv", "tekshiruv"): 1}))
        self.assertIn("1/3", result)
        self.assertIn("0/3", result)
        self.assertTrue(result.endswith("—"))


if __name__ == "__main__":
    unittest.main()
