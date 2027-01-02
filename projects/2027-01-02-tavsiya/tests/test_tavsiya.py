import json
import math
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tavsiya.data import Dataset, day, load
from tavsiya.evaluation import evaluate
from tavsiya.model import Recommender


ROOT = Path(__file__).resolve().parents[1]


class InputTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.lessons = self.folder / "lessons.csv"
        self.events = self.folder / "events.csv"
        self.lessons.write_text('\ufefflesson,title\r\nA,"Til, matn"\r\nB,Tahlil\r\n', encoding="utf-8")
        self.events.write_text("user,lesson,date\nU,A,2024-02-29\n", encoding="utf-8")

    def test_bom_quoted_title_leap_day(self):
        data = load(self.folder)
        self.assertEqual(data.titles["A"], "Til, matn")
        self.assertEqual(data.first[("U", "A")], day("2024-02-29"))

    def test_unsorted_repeats_never_leak_into_targets(self):
        self.events.write_text("user,lesson,date\nU,A,2024-05-07\n\n U , A ,2024-03-01\n"
                               "U,B,2024-04-01\nU,B,2024-04-01\n", encoding="utf-8")
        data = load(self.folder)
        self.assertEqual(data.split(day("2024-04-01")), ({"U": {"A"}}, {"U": {"B"}}))
        self.assertEqual(data.split(), ({"U": {"A", "B"}}, {}))

    def test_rejects_bad_events_with_location(self):
        for line in ["U,C,2024-02-29", "U,A,2025-02-29", "U,A,20240516", "U,A,2024-1-3",
                     ",A,2024-02-29", "A", "U,A,2024-01-01,", "bad user,A,2024-01-01",
                     'U,"broken,2024-02-01']:
            with self.subTest(line=line):
                self.events.write_text("user,lesson,date\n" + line, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "events.csv, 2-satr"):
                    load(self.folder)

    def test_invalid_catalogs(self):
        for content in ["", "title,lesson\nNom,A", "lesson,title\n", "lesson,title\nA,1\nA,2",
                        "lesson,title\nA,  ", "lesson,title\nA,x\x1b[0m"]:
            with self.subTest(content=content):
                self.lessons.write_text(content, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "lessons.csv"):
                    load(self.folder)

    def test_missing_empty_and_non_utf8_events(self):
        self.events.unlink()
        with self.assertRaises(FileNotFoundError):
            load(self.folder)
        for content in [b"user,lesson,date\n", b"user,lesson,date\n\xff"]:
            self.events.write_bytes(content)
            with self.assertRaisesRegex(ValueError, "events.csv"):
                load(self.folder)


class RankingTests(unittest.TestCase):
    def setUp(self):
        self.model = Recommender({"1": set("AB"), "2": set("AB"), "3": set("AC"),
                                  "4": set("CD"), "5": set("CD"), "6": {"C"}})

    def test_explanation_and_score(self):
        first, second, third = self.model.rank({"A"}, 3)
        self.assertEqual((first.lesson, first.anchor, first.common), ("B", "A", 2))
        self.assertAlmostEqual(first.score, (2 / math.sqrt(6)) * (2 / 4))
        self.assertEqual([second.lesson, third.lesson], ["C", "D"])
        self.assertIsNone(second.anchor)  # Only one learner completed A and C.
        self.assertEqual(second.score, 0.0)

    def test_cold_profile_and_popularity_ties(self):
        for seen in [set(), {"unobserved"}]:
            picks = self.model.rank(seen, 8)
            self.assertEqual([p.lesson for p in picks], ["C", "A", "B", "D"])
            self.assertTrue(all(p.anchor is None for p in picks))
        self.assertEqual(self.model.rank({"A"}, 1, baseline=True)[0].lesson, "C")

    def test_exhausted_catalog_and_invalid_k(self):
        self.assertEqual(self.model.rank(set("ABCD"), 5), [])
        for k in [0, -1, 1.4, True]:
            with self.assertRaises(ValueError):
                self.model.rank(set(), k)

    def test_two_anchors_and_tie_break(self):
        model = Recommender({"1": set("XYZ"), "2": set("XYZ")})
        pick, = model.rank({"Y", "X"}, 3)
        self.assertEqual((pick.anchor, pick.common, pick.score), ("X", 2, 1.0))

    def test_random_histories_against_direct_counts(self):
        rng = random.Random(102)
        for _ in range(250):
            history = {str(i): {j for j in "ABCDEFG" if rng.random() < 0.45} for i in range(9)}
            seen = {j for j in "ABCDEFG" if rng.random() < 0.4}
            counts = {j: sum(j in row for row in history.values()) for j in "ABCDEFG"}
            scores = {}
            for lesson, size in counts.items():
                if not size or lesson in seen:
                    continue
                parts = []
                for other in seen:
                    n = sum({lesson, other} <= row for row in history.values())
                    if n >= 2:
                        parts.append(n / math.sqrt(size * counts[other]) * n / (n + 2))
                scores[lesson] = math.fsum(parts)
            expected = sorted(scores, key=lambda j: (-scores[j], -counts[j], j))
            actual = Recommender(history).rank(seen, 4)
            self.assertEqual([p.lesson for p in actual], expected[:4])
            for pick in actual:
                self.assertAlmostEqual(pick.score, scores[pick.lesson])


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        old = day("2026-01-01")
        self.cutoff = day("2026-02-01")
        train = {"u": "A", "p": "ABC", "q": "ABD", "r": "CD", "s": "CD"}
        pairs = {(user, item): old for user, items in train.items() for item in items}
        pairs.update({("u", "B"): self.cutoff, ("u", "E"): self.cutoff, ("new", "C"): self.cutoff})
        self.data = Dataset({c: c for c in "ABCDE"}, pairs)

    def test_hand_computed_metrics_and_unseen_lesson(self):
        # u needs B and E. Personalized: B,C. Baseline: C,D. E cannot be learned.
        # The new user needs C, ranked second by both methods (A,C).
        result = evaluate(self.data, self.cutoff, 2)
        self.assertEqual((result["users"], result["new_users"]), (2, 1))
        self.assertEqual((result["targets"], result["unseen_targets"]), (3, 1))
        self.assertEqual(result["personalized"], {"recall": 0.75, "mrr": 0.75})
        self.assertEqual(result["popularity"], {"recall": 0.5, "mrr": 0.25})

    def test_future_completions_do_not_change_past(self):
        past, _ = self.data.split(self.cutoff)
        for i in range(50):
            self.data.first[(str(i), "E")] = day("2026-03-01")
        after, _ = self.data.split(self.cutoff)
        self.assertEqual(past, after)
        self.assertNotIn("E", Recommender(after).audience)
        self.assertEqual(evaluate(self.data, self.cutoff, 2)["unseen_targets"], 51)

    def test_empty_periods(self):
        for cutoff in ["2026-01-01", "2026-02-02"]:
            with self.assertRaises(ValueError):
                evaluate(self.data, day(cutoff), 3)


class CommandTests(unittest.TestCase):
    def cli(self, *args, code=0):
        run = subprocess.run([sys.executable, "-m", "tavsiya", *args], cwd=ROOT,
                             capture_output=True, encoding="utf-8", timeout=10)
        self.assertEqual(run.returncode, code, run.stderr)
        self.assertNotIn("Traceback", run.stderr)
        if code:
            self.assertFalse(run.stdout)
            self.assertIn("error:", run.stderr)
        return run.stdout

    def test_default_and_explicit_user(self):
        demo = self.cli()
        self.assertEqual(demo, self.cli("--user", "T01"))
        self.assertIn("1. N03 · Matn tasnifi", demo)
        self.assertIn("5 talaba", demo)

    def test_json_custom_profile_and_new_user(self):
        ranked = json.loads(self.cli("--seen", "V01", "V02", "V01", "--json", "-k", "1"))
        self.assertEqual(ranked["seen"], ["V01", "V02"])
        self.assertEqual([p["lesson"] for p in ranked["recommendations"]], ["V03"])
        cold = json.loads(self.cli("--seen", "--json"))
        self.assertTrue(all(p["source"] == "popularity" for p in cold["recommendations"]))
        self.assertEqual(cold["recommendations"][0]["lesson"], "P01")

    def test_external_folder_is_independent(self):
        with tempfile.TemporaryDirectory() as dest:
            path = Path(dest)
            (path / "lessons.csv").write_text("lesson,title\nK,Kitob\n", encoding="utf-8")
            (path / "events.csv").write_text("user,lesson,date\nX,K,2026-01-01\n", encoding="utf-8")
            self.assertIn("1. K · Kitob", self.cli("--data", dest))
            self.assertIn("yangi dars yo‘q", self.cli("--data", dest, "--user", "X"))

    def test_invalid_cli(self):
        for args in [("--seen", "Z00"), ("--user", "missing"), ("-k", "0"), ("--evaluate", "bad"),
                     ("--user", "T01", "--evaluate", "2026-12-01")]:
            self.cli(*args, code=2)

    def test_demo_evaluation(self):
        info = json.loads(self.cli("--evaluate", "2026-12-01", "--json"))
        self.assertEqual((info["users"], info["targets"]), (13, 16))
        self.assertAlmostEqual(info["personalized"]["recall"], 12 / 13)
        self.assertAlmostEqual(info["popularity"]["recall"], 4.5 / 13)


if __name__ == "__main__":
    unittest.main()
