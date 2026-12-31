import argparse
import io
import struct
import wave
from pathlib import Path

from .audio import demo, process
from .detect import Settings


def main():
    parser = argparse.ArgumentParser(prog="python3 -m sukut",
                                     description="WAV yozuvini sukut bo‘yicha ajratish")
    parser.add_argument("wav", nargs="?", type=Path, help="WAV fayli, berilmasa sun’iy namuna")
    parser.add_argument("-o", "--output", type=Path, help="Yangi natija papkasi")
    parser.add_argument("--db", type=float, default=-36, help="Faollik chegarasi, dBFS (−36)")
    parser.add_argument("--pause", type=int, default=400, help="Ajratuvchi sukut, ms (400)")
    parser.add_argument("--minimum", type=int, default=150, help="Eng kam faol vaqt, ms (150)")
    parser.add_argument("--pad", type=int, default=60, help="Har chetdagi zaxira, ms (60)")
    args = parser.parse_args()
    try:
        settings = Settings(args.db, args.pause, args.minimum, args.pad)
        with (args.wav.open("rb") if args.wav else io.BytesIO()) as stream:
            if not args.wav:
                demo(stream)
            rate, spans = process(stream, settings, args.output)
    except FileExistsError:
        parser.error("Natija papkasi mavjud. Yangi nom tanlang.")
    except (EOFError, wave.Error, struct.error, RuntimeError):
        # wave raises RuntimeError if a chunk extends past its RIFF container.
        parser.error("WAV faylini o‘qib bo‘lmadi. 16 bitli PCM formatni tekshiring.")
    except (ValueError, OSError) as error:
        parser.error(str(error))

    print(f"{args.wav or 'Sun’iy namuna'} · {rate} Hz · {len(spans)} ta bo‘lak")
    if not spans:
        print("Yetarli faol tovush topilmadi. Natija yozilmadi.")
        return
    for i, (start, end) in enumerate(spans, 1):
        print(f"{i:04d}   {start/rate:.3f} → {end/rate:.3f} s    {(end-start)/rate:.3f} s")
    if args.output:
        print("Jadval", args.output / "index.csv")
    else:
        print("Fayllarni saqlash uchun -o bilan yangi papka nomini bering.")


if __name__ == "__main__":
    main()
