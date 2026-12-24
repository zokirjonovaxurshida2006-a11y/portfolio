"""A sparse character TF-IDF nearest-neighbour classifier with abstention."""

import math
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Iterable

REVIEW = "tekshiruv"
MIN_SCORE = 0.25
MIN_GAP = 0.08
MIN_RELATIVE_GAP = 0.25
WEIGHTS = (0.60, 0.25, 0.15)

CYRILLIC = str.maketrans(dict(zip(
    "абвгдеёжзийклмнопрстуфхцчшщъыьэюяўқғҳ",
    "a b v g d e yo j z i y k l m n o p r s t u f x ts ch sh shch ' i ' e yu ya o' q g' h".split(),
    strict=True,
)))
APOSTROPHES = str.maketrans("", "", "'‘’ʻʼ`´‛")
COMMON = set("""
    assalomu alaykum assalom salom rahmat iltimos meni mening men ham va yoki
    uchun haqida qanday qachon qayerdan qayerga qayerda kerak nega qandaydir
    bormi bor boladi boladimi mumkin mumkinmi olaman olsam bilan bir bu shu
    yordam bering ayting sizga malumot kimga bugun yoq edi juda qaysi
""".split())


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).casefold()
    text = re.sub(r"(?<![а-яёўқғҳ])е|(?<=[аеёиоуэюяўъь])е", "ye", text)
    text = text.translate(CYRILLIC).translate(APOSTROPHES)
    # TTJ is the local abbreviation for student housing. Keep case endings.
    text = re.sub(r"\bttj(?=(?:ga|da|dan|ni|ning)?\b)", "yotoqxona", text)
    words = re.findall("[a-z]+", text.replace("wi-fi", "wifi"))
    return " ".join(w for w in words if len(w) >= 2 and w not in COMMON)


def features(clean: str) -> set[str]:
    result = set()
    for word in clean.split():
        padded = "^" + word + "$"
        for n in (3, 4, 5):
            result.update(padded[i:i + n] for i in range(len(padded) - n + 1))
    return result


@dataclass(frozen=True)
class Result:
    route: str
    reason: str
    first: str
    score: float
    second: str
    runner_up: float


class Router:
    def __init__(self, examples: Iterable[tuple[str, str]]):
        docs = []
        self.seen = set()
        labels = set()
        freq = Counter()
        for row, (label, text) in enumerate(examples, 1):
            if not re.fullmatch("[a-z][a-z0-9_]{0,39}", label) or label == REVIEW:
                raise ValueError(f"{row}-yozuv. O‘qitish bo‘limi nomi yaroqsiz.")
            clean = normalize(text)
            if not clean:
                raise ValueError(f"{row}-yozuv. O‘qitish uchun mazmunli matn kerak.")
            terms = frozenset(features(clean))
            if terms in self.seen:
                raise ValueError(f"{row}-yozuv. O‘qitish matni tozalangandan so‘ng takrorlandi.")
            self.seen.add(terms)
            labels.add(label)
            freq.update(terms)
            docs.append((label, terms))
        if len(labels) < 2:
            raise ValueError("Kamida ikki xil bo‘lim kerak.")
        self.idf = {t: 1 + math.log((1 + len(docs)) / (1 + count))
                    for t, count in freq.items()}
        self.unseen = 1 + math.log(1 + len(docs))
        self.labels = sorted(labels)
        self.docs = [(label, self._vector(terms)) for label, terms in docs]

    def _vector(self, terms):
        # Unknown substrings contribute to length, but cannot match a document.
        weights = {t: self.idf.get(t, self.unseen) for t in terms}
        norm = math.sqrt(math.fsum(x * x for x in weights.values()))
        return {t: x / norm for t, x in weights.items() if t in self.idf}

    def predict(self, text: str) -> Result:
        result = self._rank(text)
        if result.route == REVIEW:
            return result
        # A long clause should not drown out a second, shorter request.
        parts = re.split(r"\b(?:va|ва|hamda|ҳамда)\b|[;?!]+", text, flags=re.I)
        parts = [p for p in parts if p.strip()]
        if len(parts) > 1:
            for part in parts:
                if self._rank(part).route not in (REVIEW, result.route):
                    return Result(REVIEW, "aralash", result.first, result.score,
                                  result.second, result.runner_up)
        return result

    def _rank(self, text: str) -> Result:
        terms = features(normalize(text))
        if not terms:
            return Result(REVIEW, "matn_yetarli_emas", "", 0, "", 0)
        query = self._vector(terms)
        matches = defaultdict(list)
        for label, doc in self.docs:
            similarity = math.fsum(x * query.get(t, 0.0) for t, x in doc.items())
            matches[label].append(min(1.0, similarity))
        scores = {}
        for label, values in matches.items():
            weights = WEIGHTS[:len(values)]
            nearest = sorted(values, reverse=True)[:len(weights)]
            scores[label] = math.fsum(a * b for a, b in zip(weights, nearest)) / sum(weights)
        first, second = sorted(self.labels, key=scores.get, reverse=True)[:2]
        top, other = scores[first], scores[second]
        if top < MIN_SCORE:
            route, reason = REVIEW, "moslik_past"
        elif top - other < max(MIN_GAP, MIN_RELATIVE_GAP * top):
            route, reason = REVIEW, "ballar_yaqin"
        else:
            route, reason = first, "tavsiya"
        return Result(route, reason, first if top else "", top, second if other else "", other)
