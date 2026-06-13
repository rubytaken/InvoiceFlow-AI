from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "InvoiceFlow AI"
    app_version: str = "0.1.0"
    database_url: str = "sqlite:///./data/invoiceflow.db"
    upload_dir: Path = Path("data/uploads")
    export_dir: Path = Path("exports")
    max_upload_bytes: int = 10 * 1024 * 1024
    confidence_threshold: float = 0.75
    tesseract_cmd: str | None = None
    ocr_language: str = "eng"
    api_url: str = "http://localhost:8000"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="INVOICEFLOW_",
        extra="ignore",
    )

    def ensure_directories(self) -> None:
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.export_dir.mkdir(parents=True, exist_ok=True)
        if self.database_url.startswith("sqlite:///"):
            db_path = Path(self.database_url.removeprefix("sqlite:///"))
            if str(db_path) != ":memory:":
                db_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()
