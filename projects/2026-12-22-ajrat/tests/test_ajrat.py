import csv
import json
import random
import subprocess
import sys
import unittest
from collections import Counter
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from ajrat import partition
from ajrat.files import read_csv, write_result
from ajrat.split import _audit

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "misol.csv"
OPTIONS = dict(label="holat", key="rasm", groups=["partiya"], ratios=(60, 20, 20))


def check_splits(case, rows, parts, fields):
    """Verify the actual rows, without relying on the program's report."""
    case.assertEqual(set(parts), {"train", "valid", "test"})
    case.assertTrue(all(parts.values()))
    case.assertCountEqual([r for part in parts.values() for r in part], rows)
    for a, b in combinations(parts.values(), 2):
        for field in fields:
            left = {r[field].strip() for r in a}
            right = {r[field].strip() for r in b}
            case.assertFalse(left & right)


class PartitionTests(unittest.TestCase):
    def setUp(self):
        self.header, self.rows = read_csv(EXAMPLE)

    def test_transitive_join(self):
        parts, report = partition(self.rows, **OPTIONS)
        # 01 and 04 share neither ID directly. 02 and 03 bridge the batches.
        owner = {r["namuna"]: name for name, part in parts.items() for r in part}
        self.assertEqual(len({owner[x] for x in ("01", "02", "03", "04")}), 1)
        self.assertEqual(report["components"], 12)
        check_splits(self, self.rows, parts, ("partiya", "rasm"))

    def test_order_independent_assignment_and_stable_csv_order(self):
        for seed in [0, 21, -40]:
            parts, report = partition(self.rows, seed=seed, **OPTIONS)
            reverse, other = partition(self.rows[::-1], seed=seed, **OPTIONS)
            self.assertEqual(report, other)
            for name in parts:
                self.assertEqual(parts[name], reverse[name][::-1])

    def test_columns_have_separate_namespaces(self):
        rows = [dict(a=str(i), b=str((i + 1) % 3), y="x") for i in range(3)]
        parts, report = partition(rows, label="y", groups=["a", "b"])
        self.assertEqual(report["components"], 3)
        check_splits(self, rows, parts, ["a", "b"])

    def test_duplicate_rows_are_preserved_and_trimmed_ids_stay_together(self):
        rows = self.rows + [self.rows[0].copy(), dict(self.rows[0], rasm=" P01 ", partiya="zz")]
        parts, _ = partition(rows, **OPTIONS)
        check_splits(self, rows, parts, ["rasm", "partiya"])
        self.assertIn(" P01 ", [r["rasm"] for p in parts.values() for r in p])

    def test_contradictory_source_is_rejected(self):
        self.rows[2]["holat"] = "ochiq"
        with self.assertRaisesRegex(ValueError, "turli sinflar"):
            partition(self.rows, **OPTIONS)

    def test_one_giant_group_rejected(self):
        with self.assertRaisesRegex(ValueError, "mustaqil guruh"):
            partition(self.rows[:4], **OPTIONS)

    def test_rare_label_and_large_group_generate_warnings(self):
        rows = [{"id": "large", "y": "regular"}] * 50
        rows += [{"id": str(i), "y": "rare" if i == 0 else "regular"} for i in range(4)]
        parts, report = partition(rows, key="id", label="y")
        check_splits(self, rows, parts, ["id"])
        self.assertIn("rare", {r["y"] for r in parts["train"]})
        self.assertEqual(sum("«rare»" in w for w in report["warnings"]), 2)
        self.assertTrue(any("foiz" in w for w in report["warnings"]))

    def test_empty_invalid_or_repeated_columns(self):
        for changes in [dict(label="absent"), dict(groups=["rasm"]),
                        dict(key="holat"), dict(key=None, groups=[])]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                partition(self.rows, **(OPTIONS | changes))
        with self.assertRaises(ValueError):
            partition([], **OPTIONS)
        for col in ["partiya", "holat", "rasm"]:
            with self.subTest(column=col), self.assertRaises(ValueError):
                partition([self.rows[0] | {col: "  "}] + self.rows[1:], **OPTIONS)

    def test_group_only_accepts_multiple_classes_in_one_batch(self):
        parts, report = partition(self.rows, label="holat", groups="partiya")
        self.assertEqual(report["groups"], ["partiya"])
        check_splits(self, self.rows, parts, ["partiya"])

    def test_bad_ratios(self):
        for bad in [(20, 80), (60, 20, 19), (70, 30, 0), (90, 15, -5), (60.0, 20, 20)]:
            with self.subTest(ratios=bad), self.assertRaises(ValueError):
                partition(self.rows, **(OPTIONS | dict(ratios=bad)))

    def test_independent_audit_detects_bad_assignment(self):
        with self.assertRaisesRegex(RuntimeError, "kesishdi"):
            _audit(self.rows[:4], ["train", "train", "test", "valid"], ["rasm"])

    def test_generated_multiclass_cases(self):
        for seed in range(40):
            rng = random.Random(seed)
            rows = []
            for i in range(rng.randint(3, 24)):
                for j in range(rng.randint(1, 6)):
                    row = dict(batch=str(i), photo=f"{i}-{j}", y=rng.choice("abc"))
                    rows.extend([row.copy() for _ in range(rng.randint(1, 3))])
            rng.shuffle(rows)
            parts, _ = partition(rows, label="y", groups=["batch"], key="photo", seed=seed)
            check_splits(self, rows, parts, ["batch", "photo"])


class FileTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.out = self.base / "result"
        self.source = self.base / "input.csv"

    def run_cli(self, source):
        return subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "ajrat", str(source), "--label", "holat",
             "--group", "partiya", "--key", "rasm", "--ratios", "60", "20", "20",
             "--out", str(self.out)], cwd=ROOT, capture_output=True, encoding="utf-8",
        )

    def test_real_cli_and_exported_report(self):
        run = self.run_cli(EXAMPLE)
        self.assertEqual(run.returncode, 0, run.stderr)
        report = json.loads((self.out / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(report["overlap"], {"partiya": 0, "rasm": 0})
        self.assertFalse(report["warnings"])
        parts = {}
        header, rows = read_csv(EXAMPLE)
        for name, n in [("train", 18), ("valid", 6), ("test", 6)]:
            with (self.out / f"{name}.csv").open(encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                self.assertEqual(reader.fieldnames, header)
                parts[name] = list(reader)
            self.assertEqual(len(parts[name]), n)
            counts = Counter(r["holat"] for r in parts[name])
            self.assertEqual(counts, report["splits"][name]["labels"])
            self.assertEqual(set(counts.values()), {n // 3})
        check_splits(self, rows, parts, ["rasm", "partiya"])

    def test_existing_folder_remains_untouched(self):
        self.out.mkdir()
        keep = self.out / "train.csv"
        keep.write_bytes(b"keep")
        self.assertEqual(self.run_cli(EXAMPLE).returncode, 1)
        self.assertEqual(list(self.out.iterdir()), [keep])
        self.assertEqual(keep.read_bytes(), b"keep")

    def test_bad_input_creates_no_output(self):
        self.source.write_bytes(b"\xff")
        run = self.run_cli(self.source)
        self.assertEqual(run.returncode, 1)
        self.assertIn("Xato", run.stderr)
        self.assertFalse(self.out.exists())

    def test_csv_format_errors(self):
        for body in ["", "a,b,a", "a,,c", "a,b\n1", "a,b\n1,2,3", 'a,b\n"1,2']:
            with self.subTest(body=body), self.assertRaises((ValueError, csv.Error)):
                self.source.write_text(body, encoding="utf-8")
                read_csv(self.source)

    def test_bom_quoted_fields_and_embedded_newline(self):
        self.source.write_text('id,izoh\n01,"o‘zbekcha, matn\nikki satr"\n', encoding="utf-8-sig")
        header, rows = read_csv(self.source)
        self.assertEqual(header, ["id", "izoh"])
        self.assertEqual(rows, [dict(id="01", izoh="o‘zbekcha, matn\nikki satr")])

    def test_publish_failure_rolls_back_written_files(self):
        header, rows = read_csv(EXAMPLE)
        parts, report = partition(rows, **OPTIONS)
        rename = Path.rename
        calls = []

        def interrupted(path, dest):
            if calls:
                raise OSError("simulated interruption")
            calls.append(dest)
            return rename(path, dest)

        with patch.object(Path, "rename", interrupted), self.assertRaises(OSError):
            write_result(self.out, header, parts, report)
        self.assertEqual(list(self.base.iterdir()), [])

    def test_staging_failure_leaves_no_partial_results(self):
        header, rows = read_csv(EXAMPLE)
        parts, report = partition(rows, **OPTIONS)
        with patch.object(Path, "write_text", side_effect=OSError("simulated write failure")):
            with self.assertRaises(OSError):
                write_result(self.out, header, parts, report)
        self.assertEqual(list(self.base.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
