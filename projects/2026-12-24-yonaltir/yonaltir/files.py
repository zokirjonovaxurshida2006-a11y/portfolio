"""Strict UTF-8 CSV input, non-destructive export and evaluation."""

import csv
import re
from collections import Counter
from pathlib import Path

from .model import REVIEW, Router, features, normalize

DATA = Path(__file__).resolve().parent.parent / "data"
OUTPUT = ("id", "bolim", "sabab", "nomzod_1", "ball_1", "nomzod_2", "ball_2")


def rows(path, key):
    """Validate the entire file before writing any predictions."""
    records = []
    seen = set()
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != [key, "matn"]:
            raise ValueError(f"CSV sarlavhasi {key},matn bo‘lishi kerak.")
        for row in reader:
            if not row:
                continue
            if len(row) != 2:
                raise ValueError(f"{reader.line_num}-satrda ikkita ustun bo‘lishi kerak.")
            name, text = (cell.strip() for cell in row)
            if key == "id":
                if not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name):
                    raise ValueError(f"{reader.line_num}-satrda ID yaroqsiz.")
                if name in seen:
                    raise ValueError(f"{reader.line_num}-satrda ID takrorlandi.")
                seen.add(name)
            if len(text) > 2000 or "\x00" in text:
                raise ValueError(f"{reader.line_num}-satrdagi matnni tekshiring (0–2000 belgi).")
            records.append((name, text))
    if not records:
        raise ValueError("CSV faylida yozuvlar yo‘q.")
    return records


def load_router(path=DATA / "train.csv"):
    return Router(rows(path, "bolim"))


def batch(model, path):
    output = []
    for key, text in rows(path, "id"):
        r = model.predict(text)
        output.append((key, r.route, r.reason, r.first, f"{r.score:.4f}",
                       r.second, f"{r.runner_up:.4f}"))
    return output


def export(output, path):
    # Exclusive creation also protects the input if paths are identical.
    with Path(path).open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(OUTPUT)
        writer.writerows(output)


def evaluate(model, path):
    """Count true/predicted pairs. Reserve 'tekshiruv' for out-of-scope examples."""
    counts = Counter()
    seen = set()
    for label, text in rows(path, "bolim"):
        if label != REVIEW and label not in model.labels:
            raise ValueError("Sinovda noma’lum bo‘lim bor.")
        signature = frozenset(features(normalize(text)))
        if signature in model.seen:
            raise ValueError("Sinov matni o‘qitish to‘plamida ham bor.")
        if signature in seen:
            raise ValueError("Sinov matni tozalangandan so‘ng takrorlandi.")
        seen.add(signature)
        counts[label, model.predict(text).route] += 1
    return counts


def report(counts):
    labels = sorted({x for pair in counts for x in pair} - {REVIEW}) + [REVIEW]
    total = sum(counts.values())
    correct = sum(counts[x, x] for x in labels)
    sent = sum(n for (_, pred), n in counts.items() if pred != REVIEW)
    right = correct - counts[REVIEW, REVIEW]
    lines = ["Haqiqiy bo‘lim     To‘g‘ri / jami    Boshqa natijalar"]
    for label in labels:
        size = sum(counts[label, y] for y in labels)
        if not size:
            continue
        errors = [f"{y} × {counts[label, y]}" for y in labels if y != label and counts[label, y]]
        lines.append(f"{label:<18} {counts[label, label]:>4} / {size:<7}   {', '.join(errors) or '—'}")
    lines.append(f"Jami mos qarorlar (tekshiruv bilan)    {correct}/{total} ({correct/total:.1%})")
    lines.append(f"Bo‘lim tavsiya qilingan                {sent}/{total} ({sent/total:.1%})")
    ratio = f"{right}/{sent} ({right/sent:.1%})" if sent else "—"
    lines.append(f"Tavsiyalardan to‘g‘risi                {ratio}")
    return "\n".join(lines)
