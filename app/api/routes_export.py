from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.services.export_service import ExportService


router = APIRouter(prefix="/api/export", tags=["Exports"])


@router.get("/json")
def export_json(
    document_id: list[int] | None = Query(None),
    db: Session = Depends(get_db),
):
    content = ExportService(db).to_json(document_id)
    return Response(
        content=content,
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="invoiceflow-export.json"'},
    )


@router.get("/csv")
def export_csv(
    document_id: list[int] | None = Query(None),
    db: Session = Depends(get_db),
):
    content = ExportService(db).to_csv(document_id)
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="invoiceflow-export.csv"'},
    )


@router.get("/excel")
def export_excel(
    document_id: list[int] | None = Query(None),
    db: Session = Depends(get_db),
):
    content = ExportService(db).to_excel(document_id)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="invoiceflow-export.xlsx"'},
    )
