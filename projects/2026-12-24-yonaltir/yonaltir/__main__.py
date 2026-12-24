"""Command line entry point."""

import argparse
import csv
from pathlib import Path

from .files import DATA, batch, evaluate, export, load_router, report
from .model import REVIEW


def parser():
    cli = argparse.ArgumentParser(
        prog="python3 -m yonaltir",
        description="O‘zbekcha talaba murojaatlarini saralash",
    )
    cli.add_argument("--train", type=Path, default=DATA / "train.csv", help="O‘qitish CSV fayli")
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="Namunaviy navbatni ko‘rsatish")
    one = commands.add_parser("bitta", help="Bitta xabarni tekshirish")
    one.add_argument("matn")
    queue = commands.add_parser("navbat", help="CSV navbatidan tavsiyalar olish")
    queue.add_argument("kirish", type=Path)
    queue.add_argument("-o", "--output", required=True, type=Path, help="Yangi CSV fayli")
    check = commands.add_parser("bahola", help="Belgilangan sinov to‘plamida baholash")
    check.add_argument("sinov", type=Path, nargs="?", default=DATA / "test.csv")
    return cli


def main():
    cli = parser()
    args = cli.parse_args()
    try:
        model = load_router(args.train)
        if args.command == "bahola":
            print(report(evaluate(model, args.sinov)))
        elif args.command == "bitta":
            if len(args.matn) > 2000:
                raise ValueError("Matn 2000 belgidan oshmasin.")
            result = model.predict(args.matn)
            print(f"Qaror    {result.route} ({result.reason})")
            print(f"1. {result.first or '—':<18} {result.score:.4f}")
            print(f"2. {result.second or '—':<18} {result.runner_up:.4f}")
        else:
            demo = args.command == "demo"
            output = batch(model, DATA / "inbox.csv" if demo else args.kirish)
            if demo:
                print("ID    Bo‘lim         Sabab                Birinchi ball")
                for key, route, reason, _, score, *_ in output:
                    print(f"{key:<5} {route:<14} {reason:<20} {score}")
            else:
                export(output, args.output)
                print(f"Saqlandi    {args.output}")
            review = sum(row[1] == REVIEW for row in output)
            print(f"Jami {len(output)}   ·   Tavsiya {len(output) - review}   ·   Tekshiruv {review}")
    except FileExistsError:
        cli.error("Natija fayli allaqachon mavjud. Yangi nom tanlang.")
    except UnicodeDecodeError:
        cli.error("Kirish faylini UTF-8 kodlashida saqlang.")
    except csv.Error as error:
        cli.error(f"CSV tuzilishini tekshiring ({error}).")
    except (ValueError, OSError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
