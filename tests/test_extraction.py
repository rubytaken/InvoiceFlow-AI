from decimal import Decimal

from app.services.extraction_service import ExtractionService
from app.utils.amount_utils import parse_amount
from app.utils.date_utils import parse_document_date


INVOICE_TEXT = """
ACME Technologies Ltd.
145 Market Street, Bucharest
Invoice No: INV-2025-001
Invoice Date: 12/04/2025
Due Date: 12/05/2025
Bill To: Example Customer
42 Customer Road

Description                  Qty   Unit Price   Tax     Total
Software Development Service  1     $1,200.00   $240.00 $1,440.00

Subtotal: $1,200.00
VAT: $240.00
Discount: $0.00
Grand Total: $1,440.00
"""


def test_parse_amount_handles_us_and_european_formats() -> None:
    assert parse_amount("$1,234.56") == Decimal("1234.56")
    assert parse_amount("1.234,56 EUR") == Decimal("1234.56")


def test_parse_document_date_normalizes_common_formats() -> None:
    assert parse_document_date("12/04/2025").isoformat() == "2025-04-12"
    assert parse_document_date("Apr 12, 2025").isoformat() == "2025-04-12"


def test_extracts_core_invoice_fields() -> None:
    result = ExtractionService().extract(INVOICE_TEXT)

    assert result.document_type == "invoice"
    assert result.vendor_name == "ACME Technologies Ltd."
    assert result.invoice_number == "INV-2025-001"
    assert result.invoice_date.isoformat() == "2025-04-12"
    assert result.due_date.isoformat() == "2025-05-12"
    assert result.currency == "USD"
    assert result.subtotal == Decimal("1200.00")
    assert result.tax == Decimal("240.00")
    assert result.total == Decimal("1440.00")
    assert result.customer_name == "Example Customer"
    assert result.customer_address == "42 Customer Road"


def test_extracts_a_simple_line_item() -> None:
    result = ExtractionService().extract(INVOICE_TEXT)

    assert len(result.line_items) == 1
    item = result.line_items[0]
    assert item.description == "Software Development Service"
    assert item.quantity == Decimal("1")
    assert item.unit_price == Decimal("1200.00")
    assert item.line_total == Decimal("1440.00")
