from __future__ import annotations

import argparse
import json
import random
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


VENDORS = [
    "Acme Business Systems",
    "Northstar Office Supply",
    "BluePeak Consulting",
    "Metro Market",
    "Orion Cloud Services",
]
TURKISH_VENDORS = [
    "Haymen Bilişim Teknoloji Lojistik ve Tic. Ltd. Şti.",
    "Kuzey Ofis Malzemeleri San. ve Tic. A.Ş.",
    "Mavi Bulut Yazılım Hizmetleri Ltd. Şti.",
]
CURRENCIES = ["USD", "EUR", "GBP", "RON"]
TURKISH_ITEMS = [
    "Yazılım aboneliği",
    "Danışmanlık hizmeti",
    "Ofis malzemeleri",
    "Bulut barındırma",
]
ITEMS = [
    "Software subscription",
    "Professional services",
    "Office supplies",
    "Cloud hosting",
    "Equipment maintenance",
]
PAYMENT_METHODS = ["Visa", "Mastercard", "Cash", "Bank Transfer"]


def generate_training_examples(seed: int = 42, count_per_class: int = 100) -> list[dict[str, str]]:
    rng = random.Random(seed)
    records: list[dict[str, str]] = []
    for index in range(count_per_class):
        invoice_text = _turkish_invoice_text(rng, index) if index % 2 else _invoice_text(rng, index)
        receipt_text = _turkish_receipt_text(rng, index) if index % 2 else _receipt_text(rng, index)
        records.append({"text": invoice_text, "label": "invoice"})
        records.append({"text": receipt_text, "label": "receipt"})
        records.append({"text": _unknown_text(rng, index), "label": "unknown"})
    rng.shuffle(records)
    return records


def generate_demo_files(output_dir: Path, seed: int = 42) -> list[Path]:
    output_dir = Path(output_dir)
    invoices_dir = output_dir / "invoices"
    receipts_dir = output_dir / "receipts"
    invoices_dir.mkdir(parents=True, exist_ok=True)
    receipts_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)

    invoice_text = _invoice_text(rng, 1)
    receipt_text = _receipt_text(rng, 1)
    invoice_png = invoices_dir / "sample_invoice.png"
    receipt_png = receipts_dir / "sample_receipt.png"
    invoice_pdf = invoices_dir / "sample_invoice.pdf"
    _render_text_image(invoice_text, invoice_png, (1400, 1800))
    _render_text_image(receipt_text, receipt_png, (850, 1300))
    Image.open(invoice_png).convert("RGB").save(invoice_pdf, "PDF", resolution=150)

    training_path = output_dir / "training_examples.json"
    training_path.write_text(
        json.dumps(generate_training_examples(seed, 60), indent=2),
        encoding="utf-8",
    )
    return [invoice_png, receipt_png, invoice_pdf, training_path]


def _invoice_text(rng: random.Random, index: int) -> str:
    vendor = rng.choice(VENDORS)
    currency = rng.choice(CURRENCIES)
    issued = date(2025, 1, 1) + timedelta(days=rng.randint(0, 500))
    due = issued + timedelta(days=rng.choice([14, 30, 45]))
    subtotal = rng.randint(50, 5000)
    tax_rate = rng.choice([0.05, 0.1, 0.19, 0.2])
    tax = round(subtotal * tax_rate, 2)
    total = subtotal + tax
    item = rng.choice(ITEMS)
    return (
        f"{vendor}\n"
        f"100 Business Avenue\n"
        f"INVOICE\n"
        f"Invoice No: INV-{issued.year}-{index:04d}\n"
        f"Invoice Date: {issued:%d/%m/%Y}\n"
        f"Due Date: {due:%d/%m/%Y}\n"
        f"Bill To: Example Customer Ltd.\n\n"
        f"Description Qty Unit Price Tax Total\n"
        f"{item} 1 {subtotal:.2f} {tax:.2f} {total:.2f}\n\n"
        f"Subtotal: {currency} {subtotal:.2f}\n"
        f"VAT: {currency} {tax:.2f}\n"
        f"Grand Total: {currency} {total:.2f}\n"
        f"Payment Due: {due:%d/%m/%Y}\n"
    )


def _receipt_text(rng: random.Random, index: int) -> str:
    vendor = rng.choice(VENDORS)
    currency = rng.choice(CURRENCIES)
    transaction_date = date(2025, 1, 1) + timedelta(days=rng.randint(0, 500))
    subtotal = rng.randint(5, 500)
    tax = round(subtotal * rng.choice([0.05, 0.1, 0.2]), 2)
    total = subtotal + tax
    return (
        f"{vendor}\n"
        f"RECEIPT\n"
        f"Receipt No: RCPT-{index:05d}\n"
        f"Date: {transaction_date:%Y-%m-%d}\n"
        f"Transaction ID: TX-{rng.randint(100000, 999999)}\n"
        f"{rng.choice(ITEMS)} 1 {subtotal:.2f} {tax:.2f} {total:.2f}\n"
        f"Subtotal: {currency} {subtotal:.2f}\n"
        f"Tax: {currency} {tax:.2f}\n"
        f"Total: {currency} {total:.2f}\n"
        f"Payment Method: {rng.choice(PAYMENT_METHODS)}\n"
        f"PAID\n"
    )


def _turkish_invoice_text(rng: random.Random, index: int) -> str:
    vendor = rng.choice(TURKISH_VENDORS)
    issued = date(2025, 1, 1) + timedelta(days=rng.randint(0, 500))
    due = issued + timedelta(days=rng.choice([14, 30, 45]))
    subtotal = rng.randint(50, 5000)
    tax_rate = rng.choice([0, 0.1, 0.2])
    tax = round(subtotal * tax_rate, 2)
    total = subtotal + tax
    item = rng.choice(TURKISH_ITEMS)
    return (
        f"{vendor}\n"
        "e-Arşiv Fatura\n"
        f"Fatura No: ARS{issued.year}{index:09d}\n"
        f"Fatura Tarihi: {issued:%d-%m-%Y}\n"
        f"Son Ödeme Tarihi: {due:%d-%m-%Y}\n"
        "Sayın: Örnek Müşteri Ltd. Şti.\n\n"
        "Mal Hizmet Miktar Birim Fiyat KDV Tutar\n"
        f"{item} 1 {subtotal:.2f} {tax:.2f} {total:.2f}\n\n"
        f"Mal Hizmet Toplam Tutarı: {subtotal:.2f} TL\n"
        f"Hesaplanan KDV: {tax:.2f} TL\n"
        f"Ödenecek Tutar: {total:.2f} TL\n"
    )


def _turkish_receipt_text(rng: random.Random, index: int) -> str:
    vendor = rng.choice(TURKISH_VENDORS)
    transaction_date = date(2025, 1, 1) + timedelta(days=rng.randint(0, 500))
    subtotal = rng.randint(5, 500)
    tax = round(subtotal * rng.choice([0, 0.1, 0.2]), 2)
    total = subtotal + tax
    return (
        f"{vendor}\n"
        "SATIŞ FİŞİ\n"
        f"Fiş No: FIS-{index:05d}\n"
        f"Tarih: {transaction_date:%d-%m-%Y}\n"
        f"{rng.choice(TURKISH_ITEMS)} 1 {subtotal:.2f} {tax:.2f} {total:.2f}\n"
        f"Ara Toplam: {subtotal:.2f} TL\n"
        f"KDV: {tax:.2f} TL\n"
        f"Genel Toplam: {total:.2f} TL\n"
        f"Ödeme Yöntemi: {rng.choice(PAYMENT_METHODS)}\n"
    )


def _unknown_text(rng: random.Random, index: int) -> str:
    topics = [
        "Quarterly planning notes and team objectives",
        "Warehouse inventory memo and stock observations",
        "Customer meeting summary and follow-up actions",
        "Internal policy update for remote work",
    ]
    return f"MEMO-{index:04d}\n{rng.choice(topics)}\nPrepared for internal distribution."


def _render_text_image(text: str, destination: Path, size: tuple[int, int]) -> None:
    image = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=24)
    y = 70
    for line in text.splitlines():
        draw.text((70, y), line, fill="#172033", font=font)
        y += 42
    image.save(destination)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate InvoiceFlow synthetic data.")
    parser.add_argument("--output", type=Path, default=Path("sample_data"))
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    paths = generate_demo_files(args.output, args.seed)
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
