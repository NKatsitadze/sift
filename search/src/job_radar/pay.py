"""Reads a stated salary. Anything that can be read in two ways counts as unknown, so it never works against a job."""
from __future__ import annotations

import re

EUR = {"EUR": 1.0, "USD": 0.87, "GBP": 1.15, "GEL": 0.32}   # rough on purpose: only a clear difference counts
CURRENCY = {"EUR": r"€|\beur(?:os?)?\b|евро", "USD": r"(?<![a-z])\$|\busd|\bus\$|доллар", "GBP": r"£|\bgbp\b", "GEL": r"₾|\bgel\b|лари|ლარი"}
OTHER = re.compile(r"[a-z]\$|\br\s?\d|[₽₴₹¥₺₪]|zł|\bkr\b|руб|грн|\b(?:sek|nok|dkk|inr|pln|chf|cad|aud|nzd|sgd|hkd|jpy|cny|czk|huf|ron|bgn|uah|rub|kzt|try|ils|aed|zar|brl|mxn|php|thb|idr|usdt|btc|eth)\b", re.I)
PERIOD = {"hour": r"hour|\bhr\b|/\s?h\b|в час|час\b", "day": r"\bday|\bdaily|в день", "month": r"month|\bmo\b|\bmth\b|мес|თვე", "year": r"year|\byr\b|annual|annum|\bp\.?a\b|в год|\bгод"}
PER_MONTH = {"hour": 160, "day": 21, "month": 1, "year": 1 / 12}
NUMBER = re.compile(r"(\d{1,3}(?:[ ,.\u00a0\u202f]\d{3})+(?!\d)|\d+(?:[.,]\d+)?)\s*(k\b|k(?=€|\$|£)|к\b|тыс)?(?!\s*%)", re.I)


def monthly_eur(text: str) -> float | None:
    """The top of the stated range as euros per month, or None when unclear."""
    text = re.sub(r"\b401\s?\(?k\)?", " ", text, flags=re.I)
    text = re.sub(r"(?<=\d)\s?(usd|eur|gbp|gel)", r" \1", text, flags=re.I)
    found = [c for c, p in CURRENCY.items() if re.search(p, text, re.I)]
    periods = [p for p, words in PERIOD.items() if re.search(words, text, re.I)]
    if len(found) != 1 or len(periods) > 1 or OTHER.search(re.sub(r"\bus\$", "$", text, flags=re.I)):
        return None
    amounts = [_number(m) for m in NUMBER.finditer(text)]
    if not amounts:
        return None
    top = max(amounts)
    period = periods[0] if periods else "year" if top >= 20_000 else "month" if 1_000 <= top < 10_000 else ""
    if not period:
        return None
    month = top * PER_MONTH[period] * EUR[found[0]]
    return month if 200 <= month <= 100_000 else None      # "90-130 per year" means thousands


def _number(m: re.Match) -> float:
    digits = m.group(1)
    grouped = re.fullmatch(r"\d{1,3}(?:[ ,.\u00a0\u202f]\d{3})+", digits)
    return float(re.sub(r"\D", "", digits) if grouped else digits.replace(",", ".")) * (1000 if m.group(2) else 1)


def below(text: str, minimum: int, currency: str) -> bool:
    """True only when the job clearly pays less than the minimum per month."""
    month = monthly_eur(text)
    return month is not None and month < 0.9 * minimum * EUR[currency]
