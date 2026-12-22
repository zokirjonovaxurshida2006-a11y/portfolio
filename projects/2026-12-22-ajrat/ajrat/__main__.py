"""Run with python -m ajrat from the project directory."""

import argparse
import csv
import sys
from pathlib import Path

from .files import read_csv, write_result
from .split import partition


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="python -m ajrat",
        description="CSV jadvalini manbalar kesishmaydigan uch bo‘limga ajratish.",
    )
    parser.add_argument("csv", type=Path, help="UTF-8 kodlangan CSV fayli")
    parser.add_argument("--label", required=True, help="Sinf ustuni")
    parser.add_argument("--key", help="Bir xil sinfga ega bo‘lishi shart bo‘lgan manba ID")
    parser.add_argument("--group", action="append", default=[], help="Birga saqlanadigan guruh ustuni (takrorlash mumkin)")
    parser.add_argument("--ratios", type=int, nargs=3, default=(70, 15, 15),
                        metavar=("TRAIN", "VALID", "TEST"), help="Foizlar, odatda 70 15 15")
    parser.add_argument("--seed", type=int, default=42, help="Tasodifiy tartib urug‘i")
    parser.add_argument("--out", type=Path, required=True, help="Yangi natija papkasi")
    args = parser.parse_args(argv)
    try:
        header, rows = read_csv(args.csv)
        parts, report = partition(
            rows, label=args.label, key=args.key, groups=args.group,
            ratios=args.ratios, seed=args.seed,
        )
        write_result(args.out, header, parts, report)
    except (OSError, ValueError, csv.Error, RuntimeError) as exc:
        print(f"Xato — {exc}", file=sys.stderr)
        return 1

    print(f"{report['rows']} qator · {report['components']} mustaqil guruh")
    for name, section in report["splits"].items():
        print(f"  {name:<5}  {section['rows']:>6} qator   "
              f"{section['actual_percent']:>6.2f}%  (maqsad {section['target_percent']}%)")
    print("Kesishgan ID soni — " + ", ".join(f"{k}={v}" for k, v in report["overlap"].items()))
    for warning in report["warnings"]:
        print(f"Ogohlantirish — {warning}", file=sys.stderr)
    print(f"Hisobot — {args.out / 'report.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
