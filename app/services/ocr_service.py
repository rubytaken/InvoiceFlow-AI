from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import cv2
import fitz
import numpy as np
import pytesseract
from PIL import Image, UnidentifiedImageError

from app.core.exceptions import DocumentProcessingError, OCRUnavailableError


@dataclass
class OCRPage:
    page_number: int
    text: str
    bounding_boxes: list[dict[str, object]] = field(default_factory=list)


@dataclass
class OCRResult:
    full_text: str
    pages: list[OCRPage]
    page_count: int


class OCREngine(Protocol):
    def extract(self, image: Image.Image, page_number: int) -> OCRPage: ...


class TesseractEngine:
    def __init__(
        self,
        language: str = "eng",
        command: str | None = None,
        tessdata_dir: Path | None = None,
        page_segmentation_mode: int = 6,
    ) -> None:
        self.language = language
        config_parts: list[str] = []
        if tessdata_dir is not None:
            normalized_dir = tessdata_dir.resolve().as_posix()
            config_parts.extend(("--tessdata-dir", normalized_dir))
        config_parts.extend(("--psm", str(page_segmentation_mode)))
        self.config = " ".join(config_parts)
        if command:
            pytesseract.pytesseract.tesseract_cmd = command

    def extract(self, image: Image.Image, page_number: int) -> OCRPage:
        try:
            data = pytesseract.image_to_data(
                image,
                lang=self.language,
                config=self.config,
                output_type=pytesseract.Output.DICT,
            )
        except pytesseract.TesseractNotFoundError as error:
            raise OCRUnavailableError(
                "Tesseract is not installed or INVOICEFLOW_TESSERACT_CMD is invalid."
            ) from error
        except pytesseract.TesseractError as error:
            raise DocumentProcessingError(f"OCR failed: {error}") from error

        lines: dict[tuple[int, int, int], list[str]] = {}
        boxes: list[dict[str, object]] = []
        for index, raw_text in enumerate(data["text"]):
            text = raw_text.strip()
            if not text:
                continue
            line_key = (
                int(data.get("block_num", [0] * len(data["text"]))[index]),
                int(data.get("par_num", [0] * len(data["text"]))[index]),
                int(data.get("line_num", [index] * len(data["text"]))[index]),
            )
            lines.setdefault(line_key, []).append(text)
            boxes.append(
                {
                    "text": text,
                    "left": int(data["left"][index]),
                    "top": int(data["top"][index]),
                    "width": int(data["width"][index]),
                    "height": int(data["height"][index]),
                    "confidence": float(data["conf"][index]),
                }
            )
        page_text = "\n".join(" ".join(words) for words in lines.values())
        return OCRPage(page_number=page_number, text=page_text, bounding_boxes=boxes)


class OCRService:
    def __init__(self, engine: OCREngine) -> None:
        self.engine = engine

    def process(self, file_path: Path) -> OCRResult:
        try:
            if file_path.suffix.lower() == ".pdf":
                return self._process_pdf(file_path)
            images = self._load_images(file_path)
            pages = [
                self.engine.extract(self._preprocess(image), page_number=index)
                for index, image in enumerate(images, start=1)
            ]
        except (fitz.FileDataError, UnidentifiedImageError, OSError, ValueError) as error:
            raise DocumentProcessingError(
                "The uploaded document is corrupt or unreadable."
            ) from error
        full_text = "\n\n".join(page.text for page in pages).strip()
        return OCRResult(full_text=full_text, pages=pages, page_count=len(pages))

    def _process_pdf(self, file_path: Path) -> OCRResult:
        document = fitz.open(file_path)
        try:
            if document.page_count == 0:
                raise DocumentProcessingError("The PDF contains no pages.")
            pages: list[OCRPage] = []
            for page_number, page in enumerate(document, start=1):
                native_text = page.get_text("text").strip()
                if self._has_meaningful_text(native_text):
                    pages.append(OCRPage(page_number=page_number, text=native_text))
                    continue
                pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                image = Image.frombytes(
                    "RGB",
                    (pixmap.width, pixmap.height),
                    pixmap.samples,
                )
                pages.append(
                    self.engine.extract(
                        self._preprocess(image),
                        page_number=page_number,
                    )
                )
        finally:
            document.close()
        full_text = "\n\n".join(page.text for page in pages).strip()
        return OCRResult(full_text=full_text, pages=pages, page_count=len(pages))

    @staticmethod
    def _has_meaningful_text(text: str) -> bool:
        return len(text) >= 30 and sum(character.isalpha() for character in text) >= 15

    @staticmethod
    def _load_images(file_path: Path) -> list[Image.Image]:
        image = Image.open(file_path)
        image.load()
        return [image.convert("RGB")]

    @staticmethod
    def _preprocess(image: Image.Image) -> Image.Image:
        array = np.array(image.convert("RGB"))
        gray = cv2.cvtColor(array, cv2.COLOR_RGB2GRAY)
        denoised = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
        thresholded = cv2.threshold(
            denoised,
            0,
            255,
            cv2.THRESH_BINARY + cv2.THRESH_OTSU,
        )[1]
        coordinates = np.column_stack(np.where(thresholded < 255))
        if len(coordinates) > 20:
            angle = cv2.minAreaRect(coordinates)[-1]
            angle = -(90 + angle) if angle < -45 else -angle
            if 0.2 < abs(angle) < 15:
                height, width = thresholded.shape
                matrix = cv2.getRotationMatrix2D((width / 2, height / 2), angle, 1.0)
                thresholded = cv2.warpAffine(
                    thresholded,
                    matrix,
                    (width, height),
                    flags=cv2.INTER_CUBIC,
                    borderMode=cv2.BORDER_REPLICATE,
                )
        return Image.fromarray(thresholded)
