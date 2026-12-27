import argparse
import csv
from pathlib import Path

from .files import SAMPLE, read_jobs, save
from .planner import schedule


def main():
    parser = argparse.ArgumentParser(
        prog="python3 -m navbat", description="Bir GPU uchun tajriba jadvalini tuzish."
    )
    parser.add_argument("fayl", type=Path, nargs="?", default=SAMPLE, help="CSV so‘rovlar")
    parser.add_argument("--tanaffus", type=int, default=10, help="Ishlar orasidagi daqiqalar (10)")
    parser.add_argument("--majburiy", metavar="ID", help="Jadvalga kiritilishi shart bo‘lgan so‘rov")
    parser.add_argument("-o", "--output", type=Path, help="Yangi JSON fayl")
    args = parser.parse_args()
    try:
        jobs = read_jobs(args.fayl)
        plan = schedule(jobs, args.tanaffus, args.majburiy)
        if args.output:
            save(args.output, plan, args.tanaffus, args.majburiy)
    except FileExistsError:
        parser.error("Natija fayli mavjud. Boshqa nom tanlang.")
    except UnicodeDecodeError:
        parser.error("Fayl UTF-8 kodlashida bo‘lsin.")
    except (OSError, ValueError, csv.Error) as err:
        parser.error(str(err))

    print(f"GPU jadvali  ·  {args.tanaffus} daqiqa tanaffus")
    for job in plan.selected:
        start = job.start.isoformat(" ", "minutes")
        end = job.end.isoformat(" ", "minutes")
        print(f"{start} → {end}   {job.code}   {job.points} ball")
    print(f"Jami {plan.total} ball  ·  {len(plan.selected)}/{len(jobs)} so‘rov")
    if args.majburiy:
        print(f"Majburiy so‘rov {args.majburiy}  ·  yo‘qotish {plan.optimum - plan.total} ball")
    accepted = {j.code for j in plan.selected}
    if len(accepted) < len(jobs):
        print("\nKirmagan so‘rovlar · har birini alohida kiritish shart bo‘lsa, yo‘qotiladigan ball")
        print("Taqqoslash uchun majburiy so‘rovsiz eng yaxshi natija", plan.optimum, "ball")
        for code, cost in plan.loss.items():
            if code not in accepted:
                print(f"  {code}   {cost} ball")
    if args.output:
        print("Saqlandi", args.output)


if __name__ == "__main__":
    main()
