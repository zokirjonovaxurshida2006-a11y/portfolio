"""Compare two rankings using the same date boundary, cohort and candidates."""

from datetime import date
from statistics import fmean

from .data import Dataset
from .model import Recommender


def evaluate(data: Dataset, cutoff: date, k: int) -> dict:
    past, future = data.split(cutoff)
    if not past:
        raise ValueError("Tanlangan sanadan oldin tugatilgan darslar yo‘q.")
    if not future:
        raise ValueError("Tanlangan sanadan boshlab yangi darslar topilmadi.")
    model = Recommender(past)

    def metrics(baseline):
        recalls, reciprocal_ranks = [], []
        for user, targets in future.items():
            picks = model.rank(past.get(user, set()), k, baseline=baseline)
            hits = [i for i, pick in enumerate(picks, 1) if pick.lesson in targets]
            recalls.append(len(hits) / len(targets))
            reciprocal_ranks.append(1 / hits[0] if hits else 0.0)
        return {"recall": fmean(recalls), "mrr": fmean(reciprocal_ranks)}

    return {
        "cutoff": cutoff.isoformat(),
        "k": k,
        "users": len(future),
        "new_users": len(future.keys() - past.keys()),
        "targets": sum(map(len, future.values())),
        "unseen_targets": sum(len(items.difference(model.audience)) for items in future.values()),
        "personalized": metrics(False),
        "popularity": metrics(True),
    }
