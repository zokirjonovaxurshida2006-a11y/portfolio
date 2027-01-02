"""Run with python3 -m tavsiya from the project directory."""

import argparse
import json
from pathlib import Path

from .data import Dataset, day, load
from .evaluation import evaluate
from .model import Recommender


EXAMPLE = Path(__file__).resolve().parent.parent / "example"


def recommend(data: Dataset, user: str | None, seen: list[str] | None, k: int) -> dict:
    history, _ = data.split()
    if user is not None:
        if user not in history:
            raise ValueError("Talaba kodi topilmadi. Yangi talaba uchun --seen ishlating.")
        completed = history[user]
    else:
        completed = set(seen or [])
        if completed.difference(data.titles):
            raise ValueError("--seen ichidagi dars kodini lessons.csv dan tekshiring.")

    choices = Recommender(history).rank(completed, k)
    results = []
    for pick in choices:
        results.append({
            "lesson": pick.lesson,
            "title": data.titles[pick.lesson],
            "source": "similarity" if pick.anchor else "popularity",
            "score": round(pick.score, 8),
            "learners": pick.learners,
            "anchor": pick.anchor,
            "anchor_title": data.titles.get(pick.anchor),
            "common": pick.common,
        })
    return {"k": k, "seen": sorted(completed), "recommendations": results}


def print_choices(result: dict):
    print("Tugatilgan darslar · " + (", ".join(result["seen"]) or "yo‘q"))
    if not result["recommendations"]:
        print("Tavsiya uchun tarixda qolgan yangi dars yo‘q.")
    for number, item in enumerate(result["recommendations"], 1):
        print(f"\n{number}. {item['lesson']} · {item['title']}")
        if item["anchor"]:
            print(f"   «{item['anchor_title']}» bilan birga {item['common']} talaba tugatgan.")
            print(f"   Jami o‘xshashlik balli {item['score']:.4f}")
        else:
            print(f"   Ommabop dars · {item['learners']} talaba tugatgan.")


def print_metrics(result: dict):
    k = result["k"]
    print(f"Sinov boshlanishi · {result['cutoff']}")
    print(f"Talabalar · {result['users']} (yangi {result['new_users']})")
    print(f"Yangi talaba–dars juftlari · {result['targets']} "
          f"(dars avval uchramagan {result['unseen_targets']})\n")
    print(f"{'Usul':<18} {'Recall@' + str(k):>12} {'MRR@' + str(k):>12}")
    for key, title in [("personalized", "Shaxsiy tavsiya"), ("popularity", "Ommaboplik")]:
        values = result[key]
        print(f"{title:<18} {values['recall']:>12.2%} {values['mrr']:>12.4f}")


def main():
    parser = argparse.ArgumentParser(
        prog="python3 -m tavsiya",
        description="Darslar tarixidan keyingi darslarni tavsiya qilish yoki usullarni baholash.",
    )
    parser.add_argument("--data", type=Path, metavar="PAPKA", help="lessons.csv va events.csv papkasi")
    parser.add_argument("-k", type=int, default=3, help="Natijalar soni (standart 3)")
    parser.add_argument("--json", action="store_true", help="Natijani JSON ko‘rinishida berish")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--user", metavar="KOD", help="Tarixdagi talaba kodi")
    mode.add_argument("--seen", nargs="*", metavar="DARS", help="Tugatilgan darslar, bo‘sh bo‘lsa yangi talaba")
    mode.add_argument("--evaluate", metavar="SANA", help="Sinovning birinchi kuni (YYYY-MM-DD)")
    args = parser.parse_args()
    if args.k < 1:
        parser.error("K musbat butun son bo‘lsin.")
    try:
        data = load(args.data or EXAMPLE)
        if args.evaluate is not None:
            result = evaluate(data, day(args.evaluate), args.k)
            display = print_metrics
        else:
            user = args.user
            if args.data is None and user is None and args.seen is None:
                user = "T01"
            result = recommend(data, user, args.seen, args.k)
            display = print_choices
    except (ValueError, OSError) as error:
        parser.error(str(error))

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        display(result)


if __name__ == "__main__":
    main()
