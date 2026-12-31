"""Signal analysis with positions in audio frames, end exclusive."""

import math
import sys
from array import array
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    db: float = -36
    pause: int = 400
    minimum: int = 150
    pad: int = 60

    def __post_init__(self):
        if not -90 <= self.db <= 0:
            raise ValueError("Chegara −90 dan 0 dBFS gacha bo‘lsin.")
        if any(type(v) is not int for v in (self.pause, self.minimum, self.pad)):
            raise ValueError("Vaqtlar butun millisekundlarda beriladi.")
        if self.pause < 10 or self.minimum < 1:
            raise ValueError("Sukut kamida 10 ms, faol vaqt kamida 1 ms bo‘lsin.")
        if not 0 <= 2 * self.pad <= self.pause:
            raise ValueError("Har bir chetdagi zaxira 0 dan sukutning yarmigacha bo‘lsin.")


def rms(data, channels):
    samples = array("h", data)
    if sys.byteorder != "little":
        samples.byteswap()
    frames = len(samples) // channels
    # A loud channel should not be masked by a silent or opposite-phase one.
    return max(math.sqrt(sum(x * x for x in samples[c::channels]) / frames)
               for c in range(channels))


def segments(blocks, rate, settings):
    """Merge short internal pauses. Count only active frames toward minimum."""
    pause = (rate * settings.pause + 999) // 1000
    minimum = (rate * settings.minimum + 999) // 1000
    pad = rate * settings.pad // 1000
    start = None
    cursor = end = active = 0
    result = []
    for length, loud in blocks:
        if loud:
            if start is not None and cursor - end >= pause:
                if active >= minimum:
                    result.append((max(0, start - pad), end + pad))
                start = None
            if start is None:
                start = cursor
                active = 0
            active += length
            end = cursor + length
        cursor += length
    if start is not None and active >= minimum:
        result.append((max(0, start - pad), min(cursor, end + pad)))
    return result


def scan(source, settings):
    rate, channels = source.getframerate(), source.getnchannels()
    if source.getsampwidth() != 2 or channels not in (1, 2) or source.getcomptype() != "NONE":
        raise ValueError("16 bitli PCM WAV kerak (mono yoki stereo).")
    if not 8000 <= rate <= 192000:
        raise ValueError("Namuna olish chastotasi 8000–192000 Hz bo‘lsin.")
    block = round(rate / 100)
    threshold = 32768 * 10 ** (settings.db / 20)

    def measured():
        source.rewind()
        remaining = source.getnframes()
        while remaining:
            length = min(block, remaining)
            data = source.readframes(length)
            if len(data) != length * channels * 2:
                raise ValueError("WAV fayli to‘liq emas.")
            yield length, rms(data, channels) >= threshold
            remaining -= length

    return segments(measured(), rate, settings)
