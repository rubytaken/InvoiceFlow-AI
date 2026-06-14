from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation


AMOUNT_TOKEN_PATTERN = re.compile(
    r"(?<![\w])(?:[$€£¥₹₺]\s*)?-?\d[\d., ]*"
    r"(?:\s*(?:USD|EUR|GBP|RON|CAD|AUD|JPY|INR|TRY|TL))?",
    re.IGNORECASE,
)


def parse_amount(value: str | int | float | Decimal | None) -> Decimal | None:
    if value is None or value == "":
        return None
    if isinstance(value, Decimal):
        return value.quantize(Decimal("0.01"))
    if isinstance(value, (int, float)):
        return Decimal(str(value)).quantize(Decimal("0.01"))

    cleaned = re.sub(r"[^\d,.\-]", "", value.strip())
    if not cleaned or cleaned in {"-", ".", ","}:
        return None

    comma = cleaned.rfind(",")
    dot = cleaned.rfind(".")
    if comma >= 0 and dot >= 0:
        decimal_separator = "," if comma > dot else "."
        thousands_separator = "." if decimal_separator == "," else ","
        cleaned = cleaned.replace(thousands_separator, "")
        cleaned = cleaned.replace(decimal_separator, ".")
    elif comma >= 0:
        digits_after = len(cleaned) - comma - 1
        cleaned = cleaned.replace(",", "." if digits_after in {1, 2} else "")
    elif dot >= 0 and cleaned.count(".") > 1:
        parts = cleaned.split(".")
        cleaned = "".join(parts[:-1]) + "." + parts[-1]

    try:
        return Decimal(cleaned).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def find_amounts(text: str) -> list[Decimal]:
    values: list[Decimal] = []
    for match in AMOUNT_TOKEN_PATTERN.finditer(text):
        parsed = parse_amount(match.group(0))
        if parsed is not None:
            values.append(parsed)
    return values
