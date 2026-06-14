from __future__ import annotations

import re


CURRENCY_SYMBOLS = {
    "$": "USD",
    "€": "EUR",
    "£": "GBP",
    "¥": "JPY",
    "₹": "INR",
    "₺": "TRY",
}
CURRENCY_CODES = ("USD", "EUR", "GBP", "RON", "CAD", "AUD", "JPY", "INR", "TRY")


def detect_currency(text: str) -> tuple[str, float]:
    labeled = re.search(
        r"(?:currency|döviz\s*türü|doviz\s*turu)\s*[:#-]?\s*"
        r"(USD|EUR|GBP|RON|CAD|AUD|JPY|INR|TRY|TL)\b",
        text,
        re.IGNORECASE,
    )
    if labeled:
        code = labeled.group(1).upper()
        return ("TRY" if code == "TL" else code), 0.98
    for code in CURRENCY_CODES:
        if re.search(rf"\b{code}\b", text):
            return code, 0.95
    for symbol, code in CURRENCY_SYMBOLS.items():
        if symbol in text:
            return code, 0.85
    if re.search(r"(?<![A-Z])TL(?![A-Z])", text) or re.search(
        r"\bTürk\s*Liras[ıi]\b",
        text,
        re.IGNORECASE,
    ):
        return "TRY", 0.9
    if re.search(r"\b(?:LEI|RON)\b", text.upper()):
        return "RON", 0.85
    return "UNKNOWN", 0.0
