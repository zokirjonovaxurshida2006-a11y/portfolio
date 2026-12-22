"""Keep transitive groups together and balance labelled examples."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from random import Random

NAMES = ("train", "valid", "test")


def _components(rows, columns, label):
    """Union rows sharing a value within any one of the given columns."""
    parent = list(range(len(rows)))
    size = [1] * len(rows)

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}
    for i, row in enumerate(rows):
        for col in columns:
            token = (col, row[col].strip())
            other = seen.setdefault(token, i)
            a, b = find(i), find(other)
            if a == b:
                continue
            if size[a] < size[b]:
                a, b = b, a
            parent[b] = a
            size[a] += size[b]

    members = defaultdict(list)
    for i in range(len(rows)):
        members[find(i)].append(i)

    # A value in the first grouping column can belong to only one component.
    # Sort before randomisation so shuffling the CSV does not change assignments.
    def first_id(indices):
        return min(rows[i][columns[0]].strip() for i in indices)

    return [
        Block(indices, Counter(rows[i][label].strip() for i in indices))
        for indices in sorted(members.values(), key=first_id)
    ]


@dataclass
class Block:
    indices: list[int]
    counts: Counter


@dataclass
class Bin:
    name: str
    percent: int
    total: int
    totals: Counter
    size: int = 0
    counts: Counter = field(default_factory=Counter)

    def delta(self, block):
        """Change in (missing train labels, all missing labels, squared error)."""
        step = len(block.indices)
        before = 100 * self.size - self.percent * self.total
        error = (before + 100 * step) ** 2 - before ** 2
        missing = 0
        for label, count in block.counts.items():
            old = self.counts[label]
            new = old + count
            if old == 0:
                missing -= 1
            target = self.percent * self.totals[label]
            error += (100 * new - target) ** 2 - (100 * old - target) ** 2
        return (missing if self.name == "train" else 0, missing, error)

    def apply(self, block, sign):
        self.size += sign * len(block.indices)
        for label, count in block.counts.items():
            self.counts[label] += sign * count


def _plan(blocks, totals, ratios, seed):
    """Multi-start greedy search with local moves. Never split a component."""
    rng = Random(seed)
    total = sum(totals.values())
    best = None
    for attempt in range(8):
        bins = [Bin(name, ratio, total, totals) for name, ratio in zip(NAMES, ratios)]
        order = list(range(len(blocks)))
        rng.shuffle(order)
        if attempt % 2 == 0:
            order.sort(key=lambda i: -len(blocks[i].indices))
        assignment = [0] * len(blocks)
        for pos, i in enumerate(order):
            empty = [j for j, part in enumerate(bins) if not part.size]
            choices = empty if len(order) - pos == len(empty) else range(len(bins))
            dest = min(choices, key=lambda j: bins[j].delta(blocks[i]))
            assignment[i] = dest
            bins[dest].apply(blocks[i], 1)

        for _ in range(4):
            moved = False
            for i in order:
                block = blocks[i]
                src = bins[assignment[i]]
                if src.size == len(block.indices):
                    continue
                # Return to the old bin on ties, avoiding unnecessary moves.
                src.apply(block, -1)
                dest = min(range(len(bins)), key=lambda j: (
                    bins[j].delta(block), j != assignment[i]
                ))
                bins[dest].apply(block, 1)
                moved |= dest != assignment[i]
                assignment[i] = dest
            if not moved:
                break

        missing = [sum(b.counts[k] == 0 for k in totals) for b in bins]
        error = sum(
            (100 * b.size - b.percent * total) ** 2
            + sum((100 * b.counts[k] - b.percent * n) ** 2 for k, n in totals.items())
            for b in bins
        )
        score = missing[0], sum(missing), error
        if best is None or score < best[0]:
            best = score, assignment
    return best[1]


def _audit(rows, owners, columns):
    """Check the final row assignments independently of the component graph."""
    if any(owner not in NAMES for owner in owners) or set(owners) != set(NAMES):
        raise RuntimeError("Qatorlar to‘liq taqsimlanmadi.")
    overlaps = {}
    for column in columns:
        seen = {}
        conflicts = set()
        for row, owner in zip(rows, owners, strict=True):
            value = row[column].strip()
            if seen.setdefault(value, owner) != owner:
                conflicts.add(value)
        overlaps[column] = len(conflicts)
    if any(overlaps.values()):
        raise RuntimeError("Guruhlar bo‘limlar orasida kesishdi.")
    return overlaps


def partition(rows, *, label, key=None, groups=(), ratios=(70, 15, 15), seed=42):
    """Return {split: list of original rows} and a JSON-ready audit report."""
    if not rows:
        raise ValueError("CSV faylida ma’lumot yo‘q.")
    if (len(ratios) != 3 or any(type(x) is not int or x <= 0 for x in ratios)
            or sum(ratios) != 100):
        raise ValueError("Uchta musbat butun foiz yig‘indisi 100 bo‘lishi kerak.")
    groups = [groups] if isinstance(groups, str) else list(groups)
    columns = ([key] if key is not None else []) + groups
    if not columns:
        raise ValueError("Kamida bitta --key yoki --group kiriting.")
    fields = [label, *columns]
    if len(set(fields)) != len(fields):
        raise ValueError("Ustun nomlarini takrorlamang.")

    totals = Counter()
    known = {}
    for number, row in enumerate(rows, 1):
        for col in fields:
            if col not in row:
                raise ValueError(f"Ustun topilmadi — {col}.")
            if not isinstance(row[col], str) or not row[col].strip():
                raise ValueError(f"{number}-yozuvda {col} qiymati matn bo‘lishi va bo‘sh qolmasligi kerak.")
        category = row[label].strip()
        totals[category] += 1
        if key is not None:
            value = row[key].strip()
            if known.setdefault(value, category) != category:
                raise ValueError(f"{number}-yozuvda bir xil {key} uchun turli sinflar berilgan.")

    blocks = _components(rows, columns, label)
    if len(blocks) < 3:
        raise ValueError("Uchta bo‘lim uchun kamida 3 ta mustaqil guruh kerak.")
    assignment = _plan(blocks, totals, ratios, seed)
    owners = [None] * len(rows)
    for block, dest in zip(blocks, assignment, strict=True):
        for i in block.indices:
            owners[i] = NAMES[dest]
    overlaps = _audit(rows, owners, columns)

    parts = {name: [] for name in NAMES}
    for row, name in zip(rows, owners, strict=True):
        parts[name].append(row)

    report = {
        "rows": len(rows), "components": len(blocks), "seed": seed,
        "label": label, "key": key, "groups": groups,
        "overlap": overlaps, "splits": {}, "warnings": [],
    }
    for name, target in zip(NAMES, ratios):
        counts = Counter(row[label].strip() for row in parts[name])
        actual = 100 * len(parts[name]) / len(rows)
        report["splits"][name] = {
            "rows": len(parts[name]), "target_percent": target,
            "actual_percent": round(actual, 2),
            "labels": {c: counts[c] for c in sorted(totals)},
        }
        for category in sorted(totals.keys() - counts.keys()):
            report["warnings"].append(f"{name} bo‘limida «{category}» sinfi yo‘q.")
        if abs(target - actual) > 5:
            report["warnings"].append(f"{name} ulushi maqsaddan 5 foiz punktidan ko‘p farq qiladi.")
    return parts, report
