import json
import random
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from statistics import mean

from talab.files import SAMPLE, read_sales
from talab.forecast import analyze, predict

END = date(2026, 12, 29)


class ForecastTests(unittest.TestCase):
    def test_sample(self):
        r = analyze(*read_sales(SAMPLE))
        self.assertEqual(r["method"], "weekday_mean")
        self.assertEqual(r["validation"]["weekday_mean"]["mae"], 155 / 28)
        self.assertEqual(r["holdout"]["mae"], 32 / 7)
        self.assertEqual(r["holdout"]["wape"], 32 / 688)
        self.assertEqual([d["forecast"] for d in r["forecast"]], [92, 85, 102, 131, 116, 76, 82])
        self.assertEqual(r["total"], 684)

    def test_holdout_never_affects_selection_or_its_own_prediction(self):
        history = list(range(56))
        a = analyze(history + [10] * 7, END)
        b = analyze(history + [999] * 7, END)
        self.assertEqual(a["method"], b["method"])
        self.assertEqual(a["validation"], b["validation"])
        self.assertEqual([x["forecast"] for x in a["holdout"]["days"]],
                         [x["forecast"] for x in b["holdout"]["days"]])
        self.assertNotEqual(a["holdout"]["mae"], b["holdout"]["mae"])
        self.assertNotEqual(a["total"], b["total"])

    def test_weekly_pattern_and_tie_order(self):
        week = [1, 2, 3, 4, 5, 6, 7]
        result = analyze(week * 9, END)
        self.assertEqual(result["method"], "last_week")
        self.assertEqual(result["holdout"]["mae"], 0)
        self.assertEqual([d["forecast"] for d in result["forecast"]], week)

    def test_constant_zero_no_division(self):
        result = analyze([0] * 63, END)
        self.assertIsNone(result["holdout"]["wape"])
        self.assertEqual(result["total"], 0)

    def test_rounding_and_day_alignment(self):
        history = [2] * 14 + [3] * 14
        self.assertEqual(predict(history, "weekday_mean"), [3] * 7)
        self.assertEqual(predict(list(range(28)), "daily_mean"), [24] * 7)
        self.assertEqual(predict(list(range(28)), "weekday_mean"), list(range(11, 18)))

    def test_year_and_leap_day(self):
        r = analyze([3] * 63, END)
        self.assertEqual(r["forecast"][-1]["date"], "2027-01-05")
        self.assertEqual(r["forecast"][0]["weekday"], "Chorshanba")
        leap = analyze([7] * 63, date(2024, 2, 28))
        self.assertEqual(leap["forecast"][0]["date"], "2024-02-29")
        with self.assertRaises(ValueError):
            analyze([3] * 63, date.max)

    def test_invalid_history(self):
        for bad in [-1, True, 0.5, "1", None, 1000000001]:
            with self.assertRaises(ValueError):
                analyze([2] * 62 + [bad], END)
        with self.assertRaises(ValueError):
            analyze([0] * 62, END)

    def test_reference_on_300_histories(self):
        # Compute each forecast directly by date lookup rather than list slicing.
        rng = random.Random(30)
        for _ in range(300):
            sales = [rng.randrange(500) for _ in range(rng.randint(63, 150))]
            calendar = {END - timedelta(days=i): x for i, x in enumerate(reversed(sales))}
            sums = {"last_week": 0, "daily_mean": 0, "weekday_mean": 0}
            for offset in range(34, 6, -1):
                day = END - timedelta(days=offset)
                start = END - timedelta(days=offset + (34 - offset) % 7)
                previous = [calendar[start - timedelta(days=n)] for n in range(1, 8)]
                matching = [calendar[day - timedelta(weeks=n)] for n in range(1, 5)]
                sums["last_week"] += abs(calendar[day] - matching[0])
                sums["daily_mean"] += abs(calendar[day] - int(mean(previous) + 0.5))
                sums["weekday_mean"] += abs(calendar[day] - int(mean(matching) + 0.5))
            result = analyze(sales, END)
            self.assertEqual(result["method"], min(sums, key=sums.get))
            for key in sums:
                self.assertEqual(result["validation"][key]["mae"], sums[key] / 28)


class FileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name) / "input.csv"
        self.dest = self.src.with_suffix(".json")

    def cli(self, *args, status=0):
        p = subprocess.run([sys.executable, "-m", "talab", *args], cwd=SAMPLE.parent,
                           capture_output=True, text=True, encoding="utf-8", timeout=10)
        self.assertEqual(p.returncode, status, p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p

    def test_reordered_csv_with_bom_and_zero(self):
        self.src.write_bytes(b'\xef\xbb\xbfdate,units\r\n2026-01-02,2\r\n\r\n2026-01-01,"0"\r\n')
        self.assertEqual(read_sales(self.src), ([0, 2], date(2026, 1, 2)))

    def test_first_missing_day_reported(self):
        self.src.write_text("date,units\n2024-02-28,55\n2024-03-01,44\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "2024-02-29"):
            read_sales(self.src)

    def test_invalid_data(self):
        for bad in ["", "2026-02-29,2", "20260228,3", "2026-01-01,1\n2026-01-01,1",
                    "2026-01-01,-1", "2026-01-01,3.5", "2026-01-01,", "2026-01-01,1,0",
                    "2026-01-01,1000000001", "2026-W01-1,8"]:
            self.src.write_text("date,units\n" + bad, encoding="utf-8")
            with self.assertRaises(ValueError):
                read_sales(self.src)

    def test_cli_and_json(self):
        self.assertIn("684 dona", self.cli().stdout)
        self.cli(SAMPLE, "-o", self.dest)
        self.assertEqual(json.loads(self.dest.read_text(encoding="utf-8")), analyze(*read_sales(SAMPLE)))

    def test_never_overwrite_input(self):
        self.src.write_bytes(SAMPLE.read_bytes())
        self.cli(self.src, "-o", self.src, status=2)
        self.assertEqual(self.src.read_bytes(), SAMPLE.read_bytes())

    def test_failed_read_leaves_no_output(self):
        for data in [b"\xff", b"date,units\n2026-01-01,1", b'date,units\n"abc', b"date,amount\n"]:
            self.src.write_bytes(data)
            self.cli(self.src, "-o", self.dest, status=2)
            self.assertFalse(self.dest.exists())


if __name__ == "__main__":
    unittest.main()
