from __future__ import annotations

import re
import unicodedata
from datetime import date
from decimal import Decimal
from difflib import SequenceMatcher

from app.db.schemas import ExtractedDocument, LineItemData
from app.ml.predict_document_type import DocumentTypePredictor
from app.utils.amount_utils import AMOUNT_TOKEN_PATTERN, parse_amount
from app.utils.currency_utils import detect_currency
from app.utils.date_utils import parse_document_date
from app.utils.text_cleaning import clean_text, nonempty_lines


class ExtractionService:
    LABELS = {
        "invoice_number": (
            "invoice no",
            "invoice #",
            "invoice id",
            "bill no",
            "fatura no",
            "fatura numarası",
            "fatura numarasi",
        ),
        "receipt_number": ("receipt no", "receipt #", "transaction id"),
        "invoice_date": (
            "invoice date",
            "issued date",
            "billing date",
            "fatura tarihi",
            "düzenleme tarihi",
            "duzenleme tarihi",
            "date",
        ),
        "due_date": ("due date", "payment due", "pay by"),
        "subtotal": (
            "mal hizmet toplam tutarı",
            "mal hizmet toplam tutari",
            "subtotal",
            "sub total",
            "net amount",
            "ara toplam",
        ),
        "tax": ("hesaplanan kdv", "kdv tutarı", "kdv tutari", "vat", "tax", "gst"),
        "discount": ("toplam iskonto", "iskonto", "discount"),
        "total": (
            "ödenecek tutar",
            "odenecek tutar",
            "kdv dahil toplam tutar",
            "grand total",
            "amount due",
            "balance due",
            "total amount",
            "total",
        ),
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
        if (
            subtotal is not None
            and total is not None
            and subtotal == total * 100
            and (tax is None or tax == 0)
            and (discount is None or discount == 0)
        ):
            subtotal = total
        payment_method = self.extract_payment_method(normalized)
        customer_name = self._extract_customer_name(normalized)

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
        lines = nonempty_lines(text)
        company_marker = re.compile(
            r"\b(?:ltd|limited|a\.?\s*ş|şti|şirketi|tic\.?|sanayi)\b",
            re.IGNORECASE,
        )
        # Lines that identify the customer, a label, or a document heading must never
        # be treated as the vendor, even when they contain a company suffix such as
        # "Ltd." (a common false positive for the recipient on "Bill To" lines).
        non_vendor_marker = re.compile(
            r"\b(?:bill\s*to|ship\s*to|sold\s*to|customer|sayın|sayin|"
            r"invoice|receipt|fatura|due\s*date|invoice\s*date|invoice\s*no|"
            r"subtotal|total|vat|tax|kdv)\b",
            re.IGNORECASE,
        )
        for index, line in enumerate(lines):
            if non_vendor_marker.search(line):
                continue
            combined = line
            if (
                index + 1 < len(lines)
                and company_marker.search(lines[index + 1])
                and not non_vendor_marker.search(lines[index + 1])
            ):
                combined = f"{line} {lines[index + 1]}"
            if company_marker.search(combined) and any(char.isalpha() for char in line):
                return combined[:255]

        for line in lines[:6]:
            if non_vendor_marker.search(line):
                continue
            if re.search(r"\d{2,}", line) and len(line.split()) <= 4:
                continue
            if any(char.isalpha() for char in line):
                return line[:255]
        return None

    def extract_invoice_number(self, text: str) -> str | None:
        turkish_einvoice_number = re.search(r"\b[A-Z]{3}\d{13}\b", text)
        if turkish_einvoice_number:
            return turkish_einvoice_number.group(0)
        return self._extract_identifier(text, self.LABELS["invoice_number"])

    def extract_receipt_number(self, text: str) -> str | None:
        return self._extract_identifier(text, self.LABELS["receipt_number"])

    def extract_invoice_date(self, text: str) -> date | None:
        labeled_date = self._extract_date(text, self.LABELS["invoice_date"])
        if labeled_date:
            return labeled_date
        for line in nonempty_lines(text):
            match = re.search(
                r"\b(?:0?[1-9]|[12]\d|3[01])[-/.](?:0?[1-9]|1[0-2])"
                r"[-/.](?:20\d{2})\b",
                line,
            )
            if match:
                return parse_document_date(match.group(0))
        return None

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
        items = self._extract_vertical_line_items(text)
        for line in nonempty_lines(text):
            if re.search(
                r"\b(?:ETTN|UUID|MERSIS|IBAN|VKN|TCKN|fatura\s*no|invoice\s*no)\b",
                line,
                re.IGNORECASE,
            ):
                continue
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
            item = LineItemData(
                description=description[:500],
                quantity=quantity,
                unit_price=unit_price,
                tax=tax,
                line_total=line_total,
            )
            if not any(existing.description == item.description for existing in items):
                items.append(item)
        return items

    @staticmethod
    def _extract_vertical_line_items(text: str) -> list[LineItemData]:
        lines = nonempty_lines(text)
        header_index = next(
            (
                index
                for index, line in enumerate(lines)
                if line.casefold() in {"sıra no", "sira no"}
            ),
            None,
        )
        if header_index is None:
            return []
        summary_index = next(
            (
                index
                for index in range(header_index + 1, len(lines))
                if "mal hizmet toplam tutar" in lines[index].casefold()
            ),
            len(lines),
        )
        items: list[LineItemData] = []
        index = header_index + 1
        while index + 6 < summary_index:
            if not re.fullmatch(r"\d{1,4}", lines[index]):
                index += 1
                continue
            description = lines[index + 1].strip()
            quantity = parse_amount(lines[index + 2])
            unit_price = parse_amount(lines[index + 3])
            tax = parse_amount(lines[index + 5])
            line_total = parse_amount(lines[index + 6])
            if (
                description
                and quantity is not None
                and unit_price is not None
                and tax is not None
                and line_total is not None
            ):
                items.append(
                    LineItemData(
                        description=description[:500],
                        quantity=quantity,
                        unit_price=unit_price,
                        tax=tax,
                        line_total=line_total,
                    )
                )
                index += 7
                continue
            index += 1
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
        lines = nonempty_lines(text)
        for index, line in enumerate(lines):
            if not any(label in line.lower() for label in labels):
                continue
            candidate = re.split(r"[:#]", line, maxsplit=1)[-1]
            parsed = parse_document_date(candidate)
            if parsed:
                return parsed
            if index + 1 < len(lines):
                parsed = parse_document_date(lines[index + 1])
                if parsed:
                    return parsed
        return None

    @staticmethod
    def _extract_labeled_amount(text: str, labels: tuple[str, ...]) -> Decimal | None:
        lines = nonempty_lines(text)
        ordered_labels = sorted(labels, key=len, reverse=True)
        for label in ordered_labels:
            for index in range(len(lines) - 1, -1, -1):
                if not ExtractionService._line_matches_label(lines[index], label):
                    continue
                matches = list(AMOUNT_TOKEN_PATTERN.finditer(lines[index]))
                if matches:
                    return parse_amount(matches[-1].group(0))
                if index + 1 < len(lines):
                    matches = list(AMOUNT_TOKEN_PATTERN.finditer(lines[index + 1]))
                    if matches:
                        return parse_amount(matches[-1].group(0))
        return None

    @staticmethod
    def _line_matches_label(line: str, label: str) -> bool:
        normalized_line = ExtractionService._normalize_for_matching(line)
        normalized_label = ExtractionService._normalize_for_matching(label)
        if normalized_label in normalized_line:
            return True
        if len(normalized_label) < 8:
            return False
        amount_match = AMOUNT_TOKEN_PATTERN.search(line)
        label_candidate = line[: amount_match.start()] if amount_match else line
        normalized_candidate = ExtractionService._normalize_for_matching(label_candidate).strip(
            " :#-"
        )
        return SequenceMatcher(None, normalized_label, normalized_candidate).ratio() >= 0.76

    @staticmethod
    def _normalize_for_matching(value: str) -> str:
        decomposed = unicodedata.normalize("NFKD", value.casefold().replace("ı", "i"))
        return "".join(
            character for character in decomposed if not unicodedata.combining(character)
        )

    @staticmethod
    def _extract_labeled_text(text: str, labels: tuple[str, ...]) -> str | None:
        label_pattern = "|".join(re.escape(label) for label in labels)
        match = re.search(rf"(?:{label_pattern})\s*[:#-]\s*([^\n]+)", text, re.IGNORECASE)
        return match.group(1).strip()[:255] if match else None

    @classmethod
    def _extract_customer_name(cls, text: str) -> str | None:
        labeled = cls._extract_labeled_text(text, ("bill to", "customer"))
        if labeled:
            return labeled
        lines = nonempty_lines(text)
        for index, line in enumerate(lines):
            if line.casefold() not in {"sayın", "sayin"} or index + 1 >= len(lines):
                continue
            candidate = lines[index + 1]
            if any(character.isalpha() for character in candidate):
                return candidate[:255]
        return None

    @staticmethod
    def _extract_vendor_address(text: str, vendor_name: str | None) -> str | None:
        lines = nonempty_lines(text)
        if not vendor_name:
            return None
        for index, line in enumerate(lines):
            if not vendor_name.startswith(line):
                continue
            next_index = index + 1
            if next_index < len(lines) and lines[next_index] in vendor_name:
                next_index += 1
            address_lines = []
            for candidate in lines[next_index : next_index + 4]:
                if re.search(
                    r"^(?:web|e-?posta|vergi|vkn|mersis|ticaret|e-arşiv|e-arsiv)",
                    candidate,
                    re.IGNORECASE,
                ):
                    break
                if re.search(r"\d|mah\.|cad\.|sok\.|/|istanbul", candidate, re.IGNORECASE):
                    address_lines.append(candidate)
            if address_lines:
                return ", ".join(address_lines)[:500]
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
        for index, line in enumerate(lines):
            if line.casefold() not in {"sayın", "sayin"}:
                continue
            address_lines = []
            for candidate in lines[index + 2 : index + 6]:
                if re.search(
                    r"^(?:e-?posta|tel|tckn|vkn|fatura|özelleştirme|ozellestirme)",
                    candidate,
                    re.IGNORECASE,
                ):
                    break
                if re.search(r"\d|mah\.|cad\.|sok\.|/|türkiye|turkiye", candidate, re.IGNORECASE):
                    address_lines.append(candidate)
            if address_lines:
                return ", ".join(address_lines)[:500]
        return None
