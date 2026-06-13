from __future__ import annotations

import re


CURRENCY_SYMBOLS = {
    "$": "USD",
    "€": "EUR",
    "£": "GBP",
    "¥": "JPY",
    "₹": "INR",
}
CURRENCY_CODES = ("USD", "EUR", "GBP", "RON", "CAD", "AUD", "JPY", "INR")


def detect_currency(text: str) -> tuple[str, float]:
    upper = text.upper()
    for code in CURRENCY_CODES:
        if re.search(rf"\b{code}\b", upper):
            return code, 0.95
    for symbol, code in CURRENCY_SYMBOLS.items():
        if symbol in text:
            return code, 0.85
    if re.search(r"\b(?:LEI|RON)\b", upper):
        return "RON", 0.85
    return "UNKNOWN", 0.0
