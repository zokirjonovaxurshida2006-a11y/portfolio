"""Weighted interval scheduling and opportunity costs for single reservations."""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import datetime
from typing import Iterable


@dataclass(frozen=True)
class Job:
    code: str
    start: datetime
    end: datetime
    points: int


@dataclass(frozen=True)
class Plan:
    selected: tuple[Job, ...]
    total: int
    optimum: int
    # Difference from the unconstrained optimum when forcing each job alone.
    loss: dict[str, int]


def _minute(dt: datetime) -> int:
    if not isinstance(dt, datetime) or dt.tzinfo or dt.second or dt.microsecond:
        raise ValueError("Vaqt mahalliy bo‘lsin va daqiqagacha ko‘rsatilsin.")
    return dt.toordinal() * 1440 + dt.hour * 60 + dt.minute


class _Sweep:
    """Each prefix stores a best (points, count) pair and reconstruction links."""

    def __init__(self, windows, gap):
        self.windows = sorted(windows, key=lambda w: (w[1], w[0], w[2].code))
        self.ends = []
        self.best = [(0, 0)]
        self.links = []
        for start, end, job in self.windows:
            previous = self.before(start, gap)
            pts, count = self.best[previous]
            candidate = (pts + job.points, count + 1)
            take = candidate > self.best[-1]
            self.links.append(previous if take else None)
            self.best.append(candidate if take else self.best[-1])
            self.ends.append(end)

    def before(self, start, gap):
        return bisect_right(self.ends, start - gap)

    def recover(self, n):
        jobs = []
        while n:
            jump = self.links[n - 1]
            if jump is None:
                n -= 1
            else:
                jobs.append(self.windows[n - 1][2])
                n = jump
        return jobs[::-1]


def schedule(jobs: Iterable[Job], gap: int = 0, required: str | None = None) -> Plan:
    if type(gap) is not int or not 0 <= gap <= 1440:
        raise ValueError("Tanaffus 0–1440 oralig‘idagi butun daqiqa bo‘lsin.")
    windows = []
    codes = set()
    for job in jobs:
        if not isinstance(job.code, str) or not job.code.strip() or job.code in codes:
            raise ValueError("ID bo‘sh yoki takrorlangan.")
        codes.add(job.code)
        start, end = _minute(job.start), _minute(job.end)
        if end <= start:
            raise ValueError(f"{job.code} uchun tugash vaqti boshlanishdan keyin bo‘lsin.")
        if type(job.points) is not int or not 1 <= job.points <= 1000000:
            raise ValueError(f"{job.code} uchun ball 1–1000000 oralig‘ida bo‘lsin.")
        windows.append((start, end, job))
    if required is not None and required not in codes:
        raise ValueError("Berilgan ID bilan so‘rov topilmadi.")

    left = _Sweep(windows, gap)
    # Reflect the time axis to reuse the same prefix solver for suffixes.
    right = _Sweep(((-end, -start, job) for start, end, job in windows), gap)
    optimum = left.best[-1][0]
    chosen = left.recover(len(windows))
    selected = {j.code for j in chosen}
    loss = {}
    for start, end, job in left.windows:
        i = left.before(start, gap)
        j = right.before(-end, gap)
        forced = left.best[i][0] + job.points + right.best[j][0]
        loss[job.code] = optimum - forced
        if job.code == required and required not in selected:
            chosen = left.recover(i) + [job] + right.recover(j)[::-1]
    return Plan(tuple(chosen), sum(job.points for job in chosen), optimum, loss)
