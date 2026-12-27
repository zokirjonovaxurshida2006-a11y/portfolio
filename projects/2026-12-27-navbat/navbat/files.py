"""Read validated local times and produce an explicit, portable JSON report."""

import csv
import json
import re
from datetime import datetime
from pathlib import Path

from .planner import Job

FORMAT = "%Y-%m-%d %H:%M"
HEADER = ["id", "start", "end", "points"]
SAMPLE = Path(__file__).resolve().parent.parent / "misol.csv"


def local_time(value):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}", value):
        raise ValueError("Sana va vaqt YYYY-MM-DD HH:MM shaklida bo‘lsin.")
    try:
        return datetime.strptime(value, FORMAT)
    except ValueError:
        raise ValueError("Sana yoki soat mavjud emas.") from None


def read_jobs(path):
    jobs = []
    seen = set()
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != HEADER:
            raise ValueError("CSV sarlavhasi id,start,end,points bo‘lsin.")
        for row in reader:
            if not row:
                continue
            try:
                if len(row) != 4:
                    raise ValueError("To‘rtta ustun kerak.")
                code, start, end, points = (v.strip() for v in row)
                if not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,31}", code):
                    raise ValueError("ID uchun 1–32 ta ruxsat etilgan belgi ishlating.")
                if code in seen:
                    raise ValueError("ID takrorlangan.")
                if not re.fullmatch("[0-9]{1,7}", points):
                    raise ValueError("Ustuvorlik ballini butun son bilan kiriting.")
                jobs.append(Job(code, local_time(start), local_time(end), int(points)))
                seen.add(code)
            except ValueError as err:
                raise ValueError(f"{reader.line_num}-satr. {err}") from err
    if not jobs:
        raise ValueError("CSV faylida so‘rovlar yo‘q.")
    return jobs


def save(path, plan, gap, required):
    report = {
        "gap_minutes": gap,
        "required_id": required,
        "unconstrained_points": plan.optimum,
        "scheduled_points": plan.total,
        "schedule": [
            {"id": j.code, "start": j.start.isoformat(" ", "minutes"),
             "end": j.end.isoformat(" ", "minutes"), "points": j.points}
            for j in plan.selected
        ],
        "loss_if_required_alone": plan.loss,
    }
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    with Path(path).open("x", encoding="utf-8") as stream:
        stream.write(text)
