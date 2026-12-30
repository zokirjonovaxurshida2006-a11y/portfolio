import argparse
import csv
from pathlib import Path

from .files import SAMPLE, read_sales, save_report
from .forecast import METHODS, analyze


def show(report):
    print(f"Tarix · {report['history_days']} kun · oxirgi sana {report['last_date']}")
    print("\nUsul tanlash · 4 hafta · o‘rtacha mutlaq xato (dona/kun)")
    for key, result in report["validation"].items():
        print(f"{METHODS[key]:<42} {result['mae']:>7.2f}")
    print("\nTanlangan usul · " + METHODS[report["method"]])
    test = report["holdout"]
    wape = "aniqlanmaydi" if test["wape"] is None else f"{test['wape']:.2%}"
    print(f"Alohida sinov haftasi · MAE {test['mae']:.2f} dona/kun · WAPE {wape}")
    print("\nKeyingi 7 kun · sotuv prognozi")
    for row in report["forecast"]:
        print(f"{row['date']}   {row['weekday']:<12}  {row['forecast']:>6} dona")
    print(f"Haftalik jami     {report['total']} dona")


def main():
    cli = argparse.ArgumentParser(prog="python3 -m talab",
                                  description="Kunlik savdodan bir haftalik sotuvni prognoz qilish.")
    cli.add_argument("fayl", nargs="?", type=Path, default=SAMPLE, help="date,units CSV fayli")
    cli.add_argument("-o", "--output", type=Path, help="Yangi JSON hisobot")
    args = cli.parse_args()
    try:
        report = analyze(*read_sales(args.fayl))
        if args.output:
            save_report(args.output, report)
    except FileExistsError:
        cli.error("Hisobot fayli mavjud. Boshqa nom tanlang.")
    except UnicodeDecodeError:
        cli.error("Faylni UTF-8 kodlashida saqlang.")
    except (OSError, csv.Error, ValueError) as error:
        cli.error(str(error))
    show(report)
    if args.output:
        print("Saqlandi", args.output)


if __name__ == "__main__":
    main()
