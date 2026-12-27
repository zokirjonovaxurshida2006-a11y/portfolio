import json
import random
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from itertools import combinations
from pathlib import Path

from navbat.files import SAMPLE, read_jobs
from navbat.planner import Job, schedule

BASE = datetime(2026, 12, 31, 23, 0)


def task(code, a, b, weight=1):
    return Job(code, BASE + timedelta(minutes=a), BASE + timedelta(minutes=b), weight)


def feasible(jobs, gap):
    return all(b.start - a.end >= timedelta(minutes=gap) for a, b in zip(jobs, jobs[1:]))


def brute_force(jobs, gap):
    # Check every subset, including best plans containing each specific request.
    best = {key: (0, 0) for key in [None] + [j.code for j in jobs]}
    for k in range(1, len(jobs) + 1):
        for subset in combinations(sorted(jobs, key=lambda j: j.start), k):
            if feasible(subset, gap):
                score = (sum(j.points for j in subset), k)
                best[None] = max(best[None], score)
                for j in subset:
                    best[j.code] = max(best[j.code], score)
    return best


class PlannerTests(unittest.TestCase):
    def test_demo(self):
        plan = schedule(read_jobs(SAMPLE), 10)
        self.assertEqual([j.code for j in plan.selected], list("BCEG"))
        self.assertEqual((plan.total, plan.loss["A"], plan.loss["F"]), (26, 3, 1))

    def test_empty(self):
        self.assertEqual(schedule([]).selected, ())
        self.assertEqual(schedule([]).loss, {})

    def test_endpoints_and_midnight(self):
        jobs = [task("a", 0, 60), task("b", 60, 70), task("c", 80, 90)]
        self.assertEqual(schedule(jobs).total, 3)
        self.assertEqual(schedule(jobs, 10).total, 2)
        self.assertEqual(schedule(jobs, 31).total, 1)

    def test_equal_points_prefer_more_jobs(self):
        jobs = [task("big", 0, 60, 2), task("a", 0, 30), task("b", 30, 60)]
        p = schedule(jobs)
        self.assertEqual(len(p.selected), 2)
        self.assertEqual(p.loss["big"], 0)
        self.assertEqual(schedule(jobs, required="big").selected, (jobs[0],))

    def test_input_order_independent(self):
        jobs = [task("z", 0, 30), task("a", 0, 30)]
        self.assertEqual(schedule(jobs), schedule(reversed(jobs)))
        self.assertEqual(schedule(jobs).selected[0].code, "a")

    def test_forcing_middle_keeps_both_sides(self):
        jobs = [task("ab", 0, 30, 8), task("a", 0, 9), task("b", 10, 20),
                task("c", 21, 29), task("d", 30, 50)]
        p = schedule(jobs, gap=1, required="b")
        self.assertEqual([j.code for j in p.selected], list("abcd"))
        self.assertEqual(p.loss["b"], 4)

    def test_invalid_request(self):
        a = task("a", 2, 5)
        for bad in ([a, a], [task("", 0, 2)], [task("x", 2, 2)], [task("x", 3, 2)],
                    [task("x", 0, 2, 0)], [task("x", 0, 2, True)],
                    [task("x", 0, 2, 1000001)], [Job("x", BASE.replace(second=1), a.end, 1)],
                    [Job("x", BASE.replace(tzinfo=timezone.utc), a.end, 1)]):
            with self.assertRaises(ValueError):
                schedule(bad)
        for gap in [-1, 1441, 1.5, True]:
            with self.assertRaises(ValueError):
                schedule([a], gap)
        with self.assertRaises(ValueError):
            schedule([a], required="absent")

    def test_long_schedule_without_recursion(self):
        jobs = [task(str(i), i, i + 1) for i in range(10000)]
        self.assertEqual(schedule(jobs).total, 10000)

    def test_300_random_schedules_with_and_without_required_jobs(self):
        rng = random.Random(27)
        for _ in range(300):
            jobs = []
            for n in range(rng.randint(1, 8)):
                start = rng.randrange(90)
                jobs.append(task(str(n), start, start + rng.randint(1, 35), rng.randint(1, 9)))
            gap = rng.randrange(10)
            ref = brute_force(jobs, gap)
            expected_loss = {k: ref[None][0] - score[0] for k, score in ref.items() if k is not None}
            for code, score in ref.items():
                plan = schedule(jobs, gap, code)
                self.assertEqual((plan.total, len(plan.selected)), score)
                self.assertEqual(plan.loss, expected_loss)
                self.assertTrue(feasible(plan.selected, gap))
                self.assertTrue(set(plan.selected).issubset(jobs))
                if code is not None:
                    self.assertIn(code, [j.code for j in plan.selected])


class FileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.src = Path(tmp.name) / "input.csv"
        self.out = self.src.with_name("plan.json")

    def cli(self, *args, status=0):
        p = subprocess.run([sys.executable, "-m", "navbat", *args],
                           capture_output=True, text=True, encoding="utf-8",
                           cwd=SAMPLE.parent, timeout=10)
        self.assertEqual(p.returncode, status, p.stderr)
        self.assertNotIn("Traceback", p.stderr)
        return p

    def test_csv_bom_and_leap_day(self):
        self.src.write_bytes(b'\xef\xbb\xbfid,start,end,points\r\n\r\n"A",2028-02-29 23:30,2028-03-01 01:00,2\r\n')
        jobs = read_jobs(self.src)
        self.assertEqual(jobs[0].end - jobs[0].start, timedelta(minutes=90))

    def test_bad_csv(self):
        for raw in ["", "id,start,end,points\n", "foo\nA", "id,start,end,points\nA,2",
                    "id,start,end,points\nA,2026-02-29 13:00,2026-03-01 12:00,2",
                    "id,start,end,points\nA,2026-01-01 25:00,2026-01-02 12:00,2",
                    "id,start,end,points\n=X,2026-01-01 10:00,2026-01-02 12:00,2"]:
            self.src.write_text(raw, encoding="utf-8")
            with self.assertRaises(ValueError):
                read_jobs(self.src)

    def test_demo_and_export(self):
        self.assertIn("26 ball", self.cli().stdout)
        self.cli(SAMPLE, "--tanaffus", "10", "--majburiy", "A", "-o", self.out)
        data = json.loads(self.out.read_text(encoding="utf-8"))
        self.assertEqual([j["id"] for j in data["schedule"]], list("AEG"))
        self.assertEqual(data["scheduled_points"], 23)
        self.assertEqual(data["unconstrained_points"], 26)
        self.assertEqual(data["loss_if_required_alone"]["A"], 3)

    def test_existing_file_stays_intact(self):
        self.src.write_bytes(SAMPLE.read_bytes())
        self.cli(self.src, "-o", self.src, status=2)
        self.assertEqual(self.src.read_bytes(), SAMPLE.read_bytes())

    def test_bad_input_does_not_create_output(self):
        for raw in (b"\xff", b'id,start,end,points\n"abc', SAMPLE.read_bytes() + SAMPLE.read_bytes().splitlines()[1]):
            self.src.write_bytes(raw)
            self.cli(self.src, "-o", self.out, status=2)
            self.assertFalse(self.out.exists())
        self.cli("--majburiy", "X", "-o", self.out, status=2)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
