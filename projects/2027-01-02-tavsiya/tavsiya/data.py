"""Strict CSV input and first-completion timeline."""

import csv
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path


def day(value: str) -> date:
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    raise ValueError("Haqiqiy sana kiriting (YYYY-MM-DD).")


def identifier(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value):
        raise ValueError("Kod 1–64 ta lotin harfi yoki raqamdan iborat bo‘lsin. "
                         "Birinchi belgidan keyin _ va - ham mumkin.")
    return value


def records(path: Path, columns: list[str]):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            if next(reader, None) != columns:
                raise ValueError(f"{path.name} sarlavhasi {','.join(columns)} bo‘lsin.")
            for fields in reader:
                if not fields:
                    continue
                values = [v.strip() for v in fields]
                where = f"{path.name}, {reader.line_num}-satr"
                if len(values) != len(columns) or not all(values):
                    raise ValueError(f"{where}. Ustunlar soni va bo‘sh qiymatlarni tekshiring.")
                if not all(v.isprintable() for v in values):
                    raise ValueError(f"{where}. Boshqaruv belgilari mumkin emas.")
                yield where, values
        except csv.Error as exc:
            raise ValueError(f"{path.name}, {reader.line_num}-satr. CSV tuzilishi buzilgan.") from exc
        except UnicodeDecodeError as exc:
            raise ValueError(f"{path.name} faylini UTF-8 formatida saqlang.") from exc


@dataclass
class Dataset:
    titles: dict[str, str]
    first: dict[tuple[str, str], date]

    def split(self, cutoff: date | None = None):
        """Later repeats of an old lesson are never considered new targets."""
        past, future = {}, {}
        for (user, lesson), completed in self.first.items():
            group = past if cutoff is None or completed < cutoff else future
            group.setdefault(user, set()).add(lesson)
        return past, future


def load(folder: Path) -> Dataset:
    titles = {}
    for where, (lesson, title) in records(folder / "lessons.csv", ["lesson", "title"]):
        try:
            identifier(lesson)
            if lesson in titles:
                raise ValueError("Dars kodi takrorlangan.")
        except ValueError as exc:
            raise ValueError(f"{where}. {exc}") from exc
        titles[lesson] = title
    if not titles:
        raise ValueError("lessons.csv bo‘sh. Kamida bitta dars kiriting.")

    first = {}
    for where, (user, lesson, stamp) in records(folder / "events.csv", ["user", "lesson", "date"]):
        try:
            identifier(user)
            if lesson not in titles:
                raise ValueError("Dars kodi lessons.csv da yo‘q.")
            completed = day(stamp)
        except ValueError as exc:
            raise ValueError(f"{where}. {exc}") from exc
        pair = (user, lesson)
        first[pair] = min(completed, first.get(pair, completed))
    if not first:
        raise ValueError("events.csv bo‘sh. Kamida bitta tugatilgan dars kerak.")
    return Dataset(titles, first)
