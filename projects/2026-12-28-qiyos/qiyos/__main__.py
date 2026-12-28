import argparse
import csv
import json
from pathlib import Path

from .report import SAMPLE, evaluate


def display(report):
    rows = report["utterances"]
    print(f"{len(rows)} ta yozuv · {report['reference_words']} ta etalon so‘z")
    print("Model          S      D      I     Jami       WER")
    for model, result in report["models"].items():
        rate = "—" if result["wer"] is None else f"{result['wer']:.2%}"
        print(f"{model:10} {result['S']:5}  {result['D']:5}  {result['I']:5}  "
              f"{result['errors']:7} {rate:>9}")
    print("S — almashgan, D — tushgan, I — ortiqcha")
    wins = report["wins_by_errors"]
    print(f"Kamroq xato · A {wins['model_a']} · B {wins['model_b']} · teng {wins['tie']}")
    if not report["reference_words"]:
        print("Etalonda so‘z yo‘q. WER aniqlanmaydi.")
    for name in report["models"]:
        worst = max(rows, key=lambda row: len(row[name]))
        if worst[name]:
            print(f"\n{name} · eng ko‘p xato · {worst['id']} ({len(worst[name])})")
            for change in worst[name][:5]:
                print(f"  {change['kind']}   {change['expected'] or '∅'} → {change['actual'] or '∅'}")


def main():
    parser = argparse.ArgumentParser(prog="python3 -m qiyos",
                                     description="Ikki nutq modelining so‘z xatolarini solishtirish.")
    parser.add_argument("csv", type=Path, nargs="?", default=SAMPLE, help="Juft natijalar fayli")
    parser.add_argument("-o", "--output", type=Path, help="Yangi JSON hisobot")
    args = parser.parse_args()
    try:
        report = evaluate(args.csv)
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                json.dump(report, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
    except FileExistsError:
        parser.error("Natija fayli mavjud. Boshqa nom tanlang.")
    except UnicodeDecodeError:
        parser.error("Kirish faylini UTF-8 kodlashida saqlang.")
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    display(report)
    if args.output:
        print("\nHisobot saqlandi", args.output)


if __name__ == "__main__":
    main()
