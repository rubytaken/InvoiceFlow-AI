from __future__ import annotations

import re
from datetime import date
from decimal import Decimal

from app.db.schemas import ExtractedDocument, LineItemData
from app.ml.predict_document_type import DocumentTypePredictor
from app.utils.amount_utils import AMOUNT_TOKEN_PATTERN, parse_amount
from app.utils.currency_utils import detect_currency
from app.utils.date_utils import parse_document_date
from app.utils.text_cleaning import clean_text, nonempty_lines


class ExtractionService:
    LABELS = {
        "invoice_number": ("invoice no", "invoice #", "invoice id", "bill no"),
        "receipt_number": ("receipt no", "receipt #", "transaction id"),
        "invoice_date": ("invoice date", "issued date", "billing date", "date"),
        "due_date": ("due date", "payment due", "pay by"),
        "subtotal": ("subtotal", "sub total", "net amount"),
        "tax": ("vat", "tax", "gst", "sales tax"),
        "discount": ("discount",),
        "total": ("grand total", "amount due", "balance due", "total amount", "total"),
    }

    def __init__(self, predictor: DocumentTypePredictor | None = None) -> None:
        self.predictor = predictor or DocumentTypePredictor()

    def extract(self, text: str) -> ExtractedDocument:
        normalized = clean_text(text)
        prediction = self.predictor.predict(normalized)
        currency, currency_confidence = detect_currency(normalized)
        vendor_name = self.extract_vendor_name(normalized)
        invoice_number = self.extract_invoice_number(normalized)
        receipt_number = self.extract_receipt_number(normalized)
        invoice_date = self.extract_invoice_date(normalized)
        due_date = self.extract_due_date(normalized)
        subtotal = self.extract_subtotal(normalized)
        tax = self.extract_tax(normalized)
        discount = self.extract_discount(normalized)
        total = self.extract_total(normalized)
        payment_method = self.extract_payment_method(normalized)
        customer_name = self._extract_labeled_text(normalized, ("bill to", "customer"))

        confidence = {
            "document_type": prediction.confidence,
            "vendor_name": 0.78 if vendor_name else 0.0,
            "invoice_number": 0.95 if invoice_number else 0.0,
            "receipt_number": 0.95 if receipt_number else 0.0,
            "invoice_date": 0.9 if invoice_date else 0.0,
            "due_date": 0.9 if due_date else 0.0,
            "currency": currency_confidence,
            "subtotal": 0.9 if subtotal is not None else 0.0,
            "tax": 0.88 if tax is not None else 0.0,
            "discount": 0.86 if discount is not None else 0.0,
            "total": 0.96 if total is not None else 0.0,
            "payment_method": 0.85 if payment_method else 0.0,
        }
        return ExtractedDocument(
            document_type=prediction.label,
            vendor_name=vendor_name,
            invoice_number=invoice_number,
            receipt_number=receipt_number,
            invoice_date=invoice_date,
            due_date=due_date,
            currency=currency,
            subtotal=subtotal,
            tax=tax,
            discount=discount,
            total=total,
            payment_method=payment_method,
            customer_name=customer_name,
            customer_address=self._extract_customer_address(normalized),
            vendor_address=self._extract_vendor_address(normalized, vendor_name),
            line_items=self.extract_line_items(normalized),
            field_confidence=confidence,
        )

    def extract_vendor_name(self, text: str) -> str | None:
        for line in nonempty_lines(text)[:6]:
            lower = line.lower()
            if any(word in lower for word in ("invoice", "receipt", "tax invoice", "bill to")):
                continue
            if re.search(r"\d{2,}", line) and len(line.split()) <= 4:
                continue
            if any(char.isalpha() for char in line):
                return line[:255]
        return None

    def extract_invoice_number(self, text: str) -> str | None:
        return self._extract_identifier(text, self.LABELS["invoice_number"])

    def extract_receipt_number(self, text: str) -> str | None:
        return self._extract_identifier(text, self.LABELS["receipt_number"])

    def extract_invoice_date(self, text: str) -> date | None:
        return self._extract_date(text, self.LABELS["invoice_date"])

    def extract_due_date(self, text: str) -> date | None:
        return self._extract_date(text, self.LABELS["due_date"])

    def extract_currency(self, text: str) -> str:
        return detect_currency(text)[0]

    def extract_subtotal(self, text: str) -> Decimal | None:
        return self._extract_labeled_amount(text, self.LABELS["subtotal"])

    def extract_tax(self, text: str) -> Decimal | None:
        return self._extract_labeled_amount(text, self.LABELS["tax"])

    def extract_discount(self, text: str) -> Decimal | None:
        return self._extract_labeled_amount(text, self.LABELS["discount"])

    def extract_total(self, text: str) -> Decimal | None:
        return self._extract_labeled_amount(text, self.LABELS["total"])

    def extract_payment_method(self, text: str) -> str | None:
        for method in ("Visa", "Mastercard", "American Express", "Card", "Cash", "Bank Transfer"):
            if re.search(rf"\b{re.escape(method)}\b", text, re.IGNORECASE):
                return method
        match = re.search(r"payment\s*method\s*[:#-]?\s*([^\n]+)", text, re.IGNORECASE)
        return match.group(1).strip()[:100] if match else None

    def extract_line_items(self, text: str) -> list[LineItemData]:
        items: list[LineItemData] = []
        for line in nonempty_lines(text):
            matches = list(AMOUNT_TOKEN_PATTERN.finditer(line))
            if len(matches) < 4:
                continue
            description = line[: matches[0].start()].strip(" -|")
            if not description or description.lower().startswith(("subtotal", "total", "grand")):
                continue
            values = [parse_amount(match.group(0)) for match in matches]
            if any(value is None for value in values[-4:]):
                continue
            quantity, unit_price, tax, line_total = values[-4:]
            if quantity is not None and quantity > 10000:
                continue
            items.append(
                LineItemData(
                    description=description[:500],
                    quantity=quantity,
                    unit_price=unit_price,
                    tax=tax,
                    line_total=line_total,
                )
            )
        return items

    @staticmethod
    def _extract_identifier(text: str, labels: tuple[str, ...]) -> str | None:
        label_pattern = "|".join(re.escape(label) for label in labels)
        match = re.search(
            rf"(?:{label_pattern})\s*[:#-]?\s*([A-Z0-9][A-Z0-9./_-]{{1,49}})",
            text,
            re.IGNORECASE,
        )
        return match.group(1).strip() if match else None

    @staticmethod
    def _extract_date(text: str, labels: tuple[str, ...]) -> date | None:
        for line in nonempty_lines(text):
            if not any(label in line.lower() for label in labels):
                continue
            candidate = re.split(r"[:#]", line, maxsplit=1)[-1]
            parsed = parse_document_date(candidate)
            if parsed:
                return parsed
        return None

    @staticmethod
    def _extract_labeled_amount(text: str, labels: tuple[str, ...]) -> Decimal | None:
        ordered_labels = sorted(labels, key=len, reverse=True)
        for line in reversed(nonempty_lines(text)):
            lower = line.lower()
            if not any(re.search(rf"\b{re.escape(label)}\b", lower) for label in ordered_labels):
                continue
            matches = list(AMOUNT_TOKEN_PATTERN.finditer(line))
            if matches:
                return parse_amount(matches[-1].group(0))
        return None

    @staticmethod
    def _extract_labeled_text(text: str, labels: tuple[str, ...]) -> str | None:
        label_pattern = "|".join(re.escape(label) for label in labels)
        match = re.search(rf"(?:{label_pattern})\s*[:#-]\s*([^\n]+)", text, re.IGNORECASE)
        return match.group(1).strip()[:255] if match else None

    @staticmethod
    def _extract_vendor_address(text: str, vendor_name: str | None) -> str | None:
        lines = nonempty_lines(text)
        if not vendor_name or vendor_name not in lines:
            return None
        index = lines.index(vendor_name)
        if index + 1 < len(lines) and re.search(r"\d", lines[index + 1]):
            return lines[index + 1][:500]
        return None

    @staticmethod
    def _extract_customer_address(text: str) -> str | None:
        lines = nonempty_lines(text)
        for index, line in enumerate(lines):
            if not re.search(r"\b(?:bill to|customer)\b", line, re.IGNORECASE):
                continue
            if index + 1 >= len(lines):
                return None
            candidate = lines[index + 1]
            if re.search(r"\d", candidate) and not re.search(
                r"\b(?:invoice|due date|subtotal|total)\b",
                candidate,
                re.IGNORECASE,
            ):
                return candidate[:500]
        return None
