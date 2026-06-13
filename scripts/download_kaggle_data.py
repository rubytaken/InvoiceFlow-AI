from __future__ import annotations

import argparse
from pathlib import Path


def download_dataset(handle: str, output_dir: Path) -> Path:
    try:
        import kagglehub
    except ImportError as error:
        raise RuntimeError(
            "Kaggle support is optional. Install requirements-kaggle.txt first."
        ) from error
    downloaded = Path(kagglehub.dataset_download(handle))
    output_dir.mkdir(parents=True, exist_ok=True)
    marker = output_dir / "SOURCE.txt"
    marker.write_text(
        f"Dataset: {handle}\nKaggleHub cache: {downloaded}\n",
        encoding="utf-8",
    )
    return downloaded


def main() -> None:
    parser = argparse.ArgumentParser(description="Optionally download a Kaggle dataset.")
    parser.add_argument("handle", help="Kaggle handle such as owner/dataset-name")
    parser.add_argument("--output", type=Path, default=Path("data/kaggle"))
    args = parser.parse_args()
    print(download_dataset(args.handle, args.output))


if __name__ == "__main__":
    main()
