"""Strict, chronological daily data and non-overwriting JSON export."""

import csv
import json
import re
from datetime import date
from pathlib import Path

SAMPLE = Path(__file__).resolve().parent.parent / "misol.csv"


def read_sales(path):
    entries = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != ["date", "units"]:
            raise ValueError("Birinchi satr date,units bo‘lishi kerak.")
        for row in reader:
            if not row:
                continue
            n = reader.line_num
            if len(row) != 2:
                raise ValueError(f"{n}-satrda ikkita ustun kerak.")
            raw, value = (cell.strip() for cell in row)
            try:
                day = date.fromisoformat(raw)
                if raw != day.isoformat():
                    raise ValueError
            except ValueError:
                raise ValueError(f"{n}-satrda YYYY-MM-DD shaklidagi haqiqiy sana kerak.") from None
            if day in entries:
                raise ValueError(f"{n}-satrda {day} sanasi takrorlandi.")
            if not re.fullmatch("[0-9]{1,10}", value) or int(value) > 1_000_000_000:
                raise ValueError(f"{n}-satrda 0 dan 1 000 000 000 gacha butun son kiriting.")
            entries[day] = int(value)
    if not entries:
        raise ValueError("Faylda sotuv yozuvlari yo‘q.")
    days = sorted(entries)
    for before, after in zip(days, days[1:]):
        if (after - before).days != 1:
            missing = date.fromordinal(before.toordinal() + 1)
            raise ValueError(f"{missing} sanasi yetishmaydi. Shu kunni tekshiring.")
    return [entries[d] for d in days], days[-1]


def save_report(path, report):
    text = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    with Path(path).open("x", encoding="utf-8") as stream:
        stream.write(text + "\n")
