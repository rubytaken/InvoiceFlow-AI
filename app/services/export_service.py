from __future__ import annotations

import json
from io import BytesIO

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ExportError
from app.db.models import Document
from app.db.schemas import DocumentRead


class ExportService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def to_json(self, document_ids: list[int] | None = None) -> str:
        records = [self._record(document) for document in self._documents(document_ids)]
        return json.dumps(records, indent=2, ensure_ascii=False, default=str)

    def to_csv(self, document_ids: list[int] | None = None) -> bytes:
        records = []
        for document in self._documents(document_ids):
            record = self._record(document)
            record["line_items"] = json.dumps(record["line_items"], ensure_ascii=False)
            record["correction_logs"] = json.dumps(record["correction_logs"], ensure_ascii=False)
            records.append(record)
        return pd.DataFrame(records).to_csv(index=False).encode("utf-8")

    def to_excel(self, document_ids: list[int] | None = None) -> bytes:
        try:
            documents = self._documents(document_ids)
            document_rows = []
            line_item_rows = []
            correction_rows = []
            for document in documents:
                record = self._record(document)
                line_items = record.pop("line_items")
                corrections = record.pop("correction_logs")
                record["warnings"] = json.dumps(record["warnings"], ensure_ascii=False)
                record["field_confidence"] = json.dumps(record["field_confidence"])
                document_rows.append(record)
                line_item_rows.extend(line_items)
                correction_rows.extend(corrections)
            buffer = BytesIO()
            with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
                pd.DataFrame(document_rows).to_excel(
                    writer,
                    sheet_name="Documents",
                    index=False,
                )
                pd.DataFrame(line_item_rows).to_excel(
                    writer,
                    sheet_name="Line Items",
                    index=False,
                )
                pd.DataFrame(correction_rows).to_excel(
                    writer,
                    sheet_name="Correction Logs",
                    index=False,
                )
            return buffer.getvalue()
        except Exception as error:
            raise ExportError("The Excel export could not be generated.") from error

    def _documents(self, document_ids: list[int] | None) -> list[Document]:
        statement = select(Document).options(
            selectinload(Document.line_items),
            selectinload(Document.correction_logs),
        )
        if document_ids:
            statement = statement.where(Document.id.in_(document_ids))
        return list(self.session.scalars(statement.order_by(Document.id)).all())

    @staticmethod
    def _record(document: Document) -> dict[str, object]:
        record = DocumentRead.model_validate(document).model_dump(mode="json")
        for item in record["line_items"]:
            item["document_id"] = document.id
        for correction in record["correction_logs"]:
            correction["document_id"] = document.id
        return record
