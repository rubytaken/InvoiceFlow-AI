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

TURKISH_EINVOICE_TEXT = """
SAYIN
Emre Tosman
Bahçelievler Mah. 2773 Sok.
Burhaniye/ Balıkesir / Türkiye
Fatura No:
ARS2023000195523
Fatura Tarihi:
12-11-2023
HAYMEN BİLİŞİM TEKNOLOJİ LOJİSTİK VE
TİC.LTD.ŞTİ
Kartaltepe Mah. 1.Malazgirt Cad. No:10/2 C BLOK
KÜÇÜKÇEKMECE/ İstanbul
e-Arşiv Fatura
ETTN: 659cc791-7d99-4128-ac03-fdeb8059e1d3
Döviz Türü: TRY
Sıra No
Mal Hizmet
Miktar
Birim Fiyat
KDV Oranı
KDV Tutarı
Mal Hizmet Tutarı
1
DIGITAL PIN
1 Adet
5,36TL
%0
0,00TL
5,36TL
Mal Hizmet Toplam Tutarı
5,36TL
Toplam İskonto
0,00TL
Hesaplanan KDV(%0)
0,00TL
KDV Dahil Toplam Tutar
5,36TL
Ödenecek Tutar
5,36TL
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


def test_vendor_name_ignores_customer_with_company_suffix() -> None:
    text = """
    Acme Business Systems
    100 Business Avenue
    INVOICE
    Invoice No: INV-2026-0001
    Invoice Date: 15/01/2026
    Due Date: 14/02/2026
    Bill To: Example Customer Ltd.
    Subtotal: USD 2056.00
    VAT: USD 205.60
    Grand Total: USD 2261.60
    """

    result = ExtractionService().extract(text)

    assert result.vendor_name == "Acme Business Systems"
    assert result.customer_name == "Example Customer Ltd."


def test_extracts_a_simple_line_item() -> None:
    result = ExtractionService().extract(INVOICE_TEXT)

    assert len(result.line_items) == 1
    item = result.line_items[0]
    assert item.description == "Software Development Service"
    assert item.quantity == Decimal("1")
    assert item.unit_price == Decimal("1200.00")
    assert item.line_total == Decimal("1440.00")


def test_extracts_turkish_einvoice_fields_and_vertical_line_item() -> None:
    result = ExtractionService().extract(TURKISH_EINVOICE_TEXT)

    assert result.document_type == "invoice"
    assert result.vendor_name == "HAYMEN BİLİŞİM TEKNOLOJİ LOJİSTİK VE TİC.LTD.ŞTİ"
    assert result.invoice_number == "ARS2023000195523"
    assert result.invoice_date.isoformat() == "2023-11-12"
    assert result.currency == "TRY"
    assert result.subtotal == Decimal("5.36")
    assert result.tax == Decimal("0.00")
    assert result.discount == Decimal("0.00")
    assert result.total == Decimal("5.36")
    assert result.customer_name == "Emre Tosman"
    assert result.customer_address == (
        "Bahçelievler Mah. 2773 Sok., Burhaniye/ Balıkesir / Türkiye"
    )
    assert result.vendor_address == (
        "Kartaltepe Mah. 1.Malazgirt Cad. No:10/2 C BLOK, KÜÇÜKÇEKMECE/ İstanbul"
    )
    assert len(result.line_items) == 1
    assert result.line_items[0].description == "DIGITAL PIN"
    assert result.line_items[0].quantity == Decimal("1.00")
    assert result.line_items[0].unit_price == Decimal("5.36")
    assert result.line_items[0].tax == Decimal("0.00")
    assert result.line_items[0].line_total == Decimal("5.36")


def test_extracts_amounts_from_noisy_turkish_ocr_labels() -> None:
    result = ExtractionService().extract(
        """
        HAYMEN BILISIM LTD STI
        e-Arsiv Fatura
        Fatura No: ARS2023000195523
        Val Hizmet Toplam Tutary 336,00TL
        Taplam lskonto 0,00TL
        Hesaplanan KDV(%0) 0,00TL
        Oilenecek Tatar 336,00TL
        """
    )

    assert result.subtotal == Decimal("336.00")
    assert result.discount == Decimal("0.00")
    assert result.tax == Decimal("0.00")
    assert result.total == Decimal("336.00")


def test_recovers_fields_from_column_misaligned_turkish_ocr() -> None:
    result = ExtractionService().extract(
        """
        HAYMEN BILISIM TEKNOLOJI LOJISTIK VE TIC LTD STI
        e-Arsiv Fatura
        BN [Fatura Ne: o |ARS2023000195523
        Bahcelievler Mah. 2773 Sok. atura No:
        Burhaniye / Balikesir / Turkiye 12-11-2023
        Mal Hizmet Toplam Tutari 536TL
        Toplam Iskonto 0,00TL
        Hesaplanan KDV(%0) 0,00TL
        Odenecek Tutar 5,36TL
        """
    )

    assert result.invoice_number == "ARS2023000195523"
    assert result.invoice_date.isoformat() == "2023-11-12"
    assert result.subtotal == Decimal("5.36")
    assert result.total == Decimal("5.36")
