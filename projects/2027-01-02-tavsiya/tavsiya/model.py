"""Item-to-item collaborative filtering over binary completions."""

from collections import defaultdict
from dataclasses import dataclass
from math import fsum, sqrt


@dataclass(frozen=True)
class Pick:
    lesson: str
    learners: int
    score: float
    anchor: str | None
    common: int


class Recommender:
    def __init__(self, history: dict[str, set[str]]):
        # Only observed lessons are eligible, even if the catalog has future titles.
        audience = defaultdict(set)
        for user, lessons in history.items():
            for lesson in lessons:
                audience[lesson].add(user)
        self.audience = dict(audience)
        self.popular = sorted(audience, key=lambda lesson: (-len(audience[lesson]), lesson))

    def _pick(self, lesson: str, anchors: list[str]) -> Pick:
        target = self.audience[lesson]
        parts = []
        best, anchor, common = 0.0, None, 0
        for source in anchors:
            people = self.audience[source]
            overlap = len(people & target)
            if overlap < 2:
                continue
            cosine = overlap / sqrt(len(people) * len(target))
            contribution = cosine * overlap / (overlap + 2)
            parts.append(contribution)
            if contribution > best:
                best, anchor, common = contribution, source, overlap
        return Pick(lesson, len(target), fsum(parts), anchor, common)

    def rank(self, seen: set[str], k: int, *, baseline: bool = False) -> list[Pick]:
        if type(k) is not int or k < 1:
            raise ValueError("K musbat butun son bo‘lsin.")
        anchors = [] if baseline else sorted(seen.intersection(self.audience))
        result = [self._pick(item, anchors) for item in self.popular if item not in seen]
        # Stable sorting retains popularity then code order for ties and zero scores.
        result.sort(key=lambda pick: -pick.score)
        return result[:k]
