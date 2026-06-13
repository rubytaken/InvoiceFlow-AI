from __future__ import annotations

import re
from pathlib import Path
from uuid import uuid4

from app.core.exceptions import UnsupportedFileError, UploadTooLargeError


class FileService:
    ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}
    MIME_TYPES = {
        ".pdf": "application/pdf",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
    }

    def __init__(self, upload_dir: Path, max_upload_bytes: int) -> None:
        self.upload_dir = Path(upload_dir)
        self.max_upload_bytes = max_upload_bytes
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def save(self, filename: str, content_type: str | None, content: bytes) -> Path:
        suffix = Path(filename).suffix.lower()
        if suffix not in self.ALLOWED_EXTENSIONS:
            raise UnsupportedFileError("Unsupported file type. Use PDF, PNG, JPG, or JPEG.")
        expected_mime = self.MIME_TYPES[suffix]
        if content_type and content_type not in {expected_mime, "application/octet-stream"}:
            raise UnsupportedFileError("File content type does not match its extension.")
        if len(content) > self.max_upload_bytes:
            raise UploadTooLargeError(
                f"Upload exceeds the {self.max_upload_bytes // (1024 * 1024)} MB limit."
            )
        safe_stem = re.sub(r"[^A-Za-z0-9_-]+", "-", Path(filename).stem).strip("-") or "document"
        destination = self.upload_dir / f"{uuid4().hex}-{safe_stem}{suffix}"
        destination.write_bytes(content)
        return destination
