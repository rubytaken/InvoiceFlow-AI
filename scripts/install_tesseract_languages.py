from __future__ import annotations

import argparse
import shutil
import urllib.request
from pathlib import Path


TESSDATA_FAST_URL = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main"


def install_languages(
    destination: Path,
    source_dir: Path = Path(r"C:\Program Files\Tesseract-OCR\tessdata"),
) -> list[Path]:
    destination.mkdir(parents=True, exist_ok=True)
    installed: list[Path] = []

    english_source = source_dir / "eng.traineddata"
    english_destination = destination / "eng.traineddata"
    if not english_source.exists():
        raise FileNotFoundError(f"English Tesseract data was not found at {english_source}")
    shutil.copy2(english_source, english_destination)
    installed.append(english_destination)

    turkish_destination = destination / "tur.traineddata"
    urllib.request.urlretrieve(
        f"{TESSDATA_FAST_URL}/tur.traineddata",
        turkish_destination,
    )
    installed.append(turkish_destination)
    return installed


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Install local English and Turkish Tesseract language data."
    )
    parser.add_argument(
        "--destination",
        type=Path,
        default=Path("data/tessdata"),
    )
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=Path(r"C:\Program Files\Tesseract-OCR\tessdata"),
    )
    args = parser.parse_args()
    for path in install_languages(args.destination, args.source_dir):
        print(path)


if __name__ == "__main__":
    main()
