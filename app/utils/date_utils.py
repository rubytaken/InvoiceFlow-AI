from __future__ import annotations

from datetime import date

from dateutil import parser


def parse_document_date(value: str | date | None) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    try:
        return parser.parse(value.strip(), dayfirst=True, fuzzy=True).date()
    except (ValueError, TypeError, OverflowError):
        return None
