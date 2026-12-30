"""Select on four rolling weeks, evaluate once, then forecast the next seven days."""

from datetime import date, timedelta

WEEK = 7
HISTORY = 4 * WEEK
FOLDS = 4
MIN_DAYS = HISTORY + (FOLDS + 1) * WEEK
METHODS = {
    "last_week": "O‘tgan haftani takrorlash",
    "daily_mean": "Oxirgi 7 kun o‘rtachasi",
    "weekday_mean": "Hafta kuni bo‘yicha 4 haftalik o‘rtacha",
}
DAYS = ("Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba", "Yakshanba")


def mean(values):
    """Round half up using integer arithmetic for nonnegative sales."""
    return (2 * sum(values) + len(values)) // (2 * len(values))


def predict(history, method):
    if len(history) < HISTORY:
        raise ValueError("Prognoz uchun 28 kunlik tarix kerak.")
    tail = history[-HISTORY:]
    if method == "last_week":
        return list(tail[-WEEK:])
    if method == "daily_mean":
        return [mean(tail[-WEEK:])] * WEEK
    if method == "weekday_mean":
        return [mean(tail[offset::WEEK]) for offset in range(WEEK)]
    raise ValueError("Noma’lum usul.")


def absolute_error(actual, predicted):
    return sum(abs(a - b) for a, b in zip(actual, predicted, strict=True))


def select(history):
    """Only observations preceding the holdout may enter this function."""
    if len(history) < HISTORY + FOLDS * WEEK:
        raise ValueError("Usul tanlash uchun tarix yetarli emas.")
    errors = {key: [] for key in METHODS}
    for back in range(FOLDS, 0, -1):
        start = len(history) - back * WEEK
        past = history[start - HISTORY:start]
        actual = history[start:start + WEEK]
        for key in METHODS:
            errors[key].append(absolute_error(actual, predict(past, key)))
    totals = {key: sum(values) for key, values in errors.items()}
    winner = min(totals, key=totals.get)
    return winner, {key: {"weekly_abs_errors": errors[key], "mae": totals[key] / (FOLDS * WEEK)}
                    for key in METHODS}


def day_rows(start, forecasts, actual=None):
    rows = []
    for i, units in enumerate(forecasts):
        day = start + timedelta(days=i)
        row = {"date": day.isoformat(), "weekday": DAYS[day.weekday()], "forecast": units}
        if actual is not None:
            row.update(actual=actual[i], abs_error=abs(actual[i] - units))
        rows.append(row)
    return rows


def analyze(sales, last_date: date):
    if len(sales) < MIN_DAYS:
        raise ValueError(f"Kamida {MIN_DAYS} kunlik uzluksiz savdo kerak.")
    if any(type(x) is not int or not 0 <= x <= 1_000_000_000 for x in sales):
        raise ValueError("Sotuv miqdori 0–1 000 000 000 oralig‘idagi butun son bo‘lsin.")
    if last_date.toordinal() < len(sales) or (date.max - last_date).days < WEEK:
        raise ValueError("Sana oralig‘i taqvim chegarasidan tashqarida.")

    training, actual = sales[:-WEEK], sales[-WEEK:]
    chosen, scores = select(training)
    held = predict(training, chosen)
    error = absolute_error(actual, held)
    volume = sum(actual)
    future = predict(sales, chosen)
    return {
        "last_date": last_date.isoformat(),
        "history_days": len(sales),
        "method": chosen,
        "validation": scores,
        "holdout": {
            "mae": error / WEEK,
            "wape": error / volume if volume else None,
            "days": day_rows(last_date - timedelta(days=WEEK - 1), held, actual),
        },
        "forecast": day_rows(last_date + timedelta(days=1), future),
        "total": sum(future),
    }
