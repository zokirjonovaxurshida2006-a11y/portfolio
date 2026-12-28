"""Validate a paired CSV and aggregate word errors over the whole corpus."""

import csv
import re
from pathlib import Path

from .words import align, words

HEADER = ["id", "reference", "model_a", "model_b"]
MODELS = HEADER[2:]
SAMPLE = Path(__file__).resolve().parent.parent / "misol.csv"


def records(path):
    seen = set()
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != HEADER:
            raise ValueError("Sarlavha id,reference,model_a,model_b bo‘lsin.")
        for row in reader:
            if not row:
                continue
            line = reader.line_num
            if len(row) != 4:
                raise ValueError(f"{line}-satrda to‘rtta ustun kerak.")
            key = row[0].strip()
            if not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", key) or key in seen:
                raise ValueError(f"{line}-satrda ID yaroqsiz yoki takrorlangan.")
            seen.add(key)
            try:
                ref, a, b = map(words, row[1:])
            except ValueError as exc:
                raise ValueError(f"{line}-satr. {exc}") from exc
            yield key, ref, a, b
    if not seen:
        raise ValueError("CSV faylida namuna yo‘q.")


def evaluate(path):
    totals = {name: {"S": 0, "D": 0, "I": 0} for name in MODELS}
    wins = {"model_a": 0, "model_b": 0, "tie": 0}
    details = []
    count = 0
    for key, ref, a, b in records(path):
        count += len(ref)
        item = {"id": key, "reference_words": len(ref)}
        for name, hypothesis in zip(MODELS, (a, b)):
            edits = align(ref, hypothesis)
            item[name] = edits
            for edit in edits:
                totals[name][edit["kind"]] += 1
        difference = len(item["model_a"]) - len(item["model_b"])
        winner = "tie" if difference == 0 else "model_a" if difference < 0 else "model_b"
        wins[winner] += 1
        details.append(item)

    for result in totals.values():
        errors = result["S"] + result["D"] + result["I"]
        result["errors"] = errors
        result["wer"] = errors / count if count else None
    return {"reference_words": count, "models": totals, "wins_by_errors": wins,
            "utterances": details}
