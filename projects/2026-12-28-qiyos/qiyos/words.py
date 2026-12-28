"""Normalize words and recover a minimum-edit alignment."""

import re
import unicodedata

MARKS = str.maketrans({c: "'" for c in "‘’ʻʼ`´‛＇"})
WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)*(?:(?<=[og])')?")
LIMIT = 500


def words(text: str) -> list[str]:
    clean = unicodedata.normalize("NFC", text).casefold().translate(MARKS)
    result = WORD.findall(clean)
    if len(result) > LIMIT:
        raise ValueError(f"Har bir matn ko‘pi bilan {LIMIT} ta so‘zdan iborat bo‘lsin.")
    return result


def align(ref: list[str], hyp: list[str]) -> list[dict]:
    """Return edits in reading order. Positions refer to normalized words."""
    m, n = len(ref), len(hyp)
    # Two cost rows, one byte per backpointer. Prefer diagonal on ties.
    diag, drop, add = 0, 1, 2
    trace = [bytearray([add]) * (n + 1)]
    prev = list(range(n + 1))
    for i, source in enumerate(ref, 1):
        row = [i]
        steps = bytearray(n + 1)
        steps[0] = drop
        for j, target in enumerate(hyp, 1):
            costs = (prev[j - 1] + (source != target), prev[j] + 1, row[-1] + 1)
            best = min(costs)
            row.append(best)
            steps[j] = costs.index(best)
        trace.append(steps)
        prev = row

    changes = []
    i, j = m, n
    while i or j:
        step = trace[i][j]
        a = i if step != add else None
        b = j if step != drop else None
        if a:
            i -= 1
        if b:
            j -= 1
        if step == diag and ref[i] == hyp[j]:
            continue
        changes.append({
            "kind": ("S", "D", "I")[step],
            "ref_index": a, "hyp_index": b,
            "expected": ref[i] if a else None,
            "actual": hyp[j] if b else None,
        })
    return changes[::-1]
