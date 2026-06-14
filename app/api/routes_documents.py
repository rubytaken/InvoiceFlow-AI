from datetime import date

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.db.schemas import DocumentList, DocumentRead, DocumentUpdate, RawTextResponse
from app.services.document_service import DocumentService
from app.services.processing_service import ProcessingService


router = APIRouter(prefix="/api/documents", tags=["Documents"])


@router.get("", response_model=DocumentList)
def list_documents(
    search: str | None = None,
    document_type: str | None = None,
    status_filter: str | None = Query(None, alias="status"),
    min_confidence: float | None = Query(None, ge=0, le=1),
    max_confidence: float | None = Query(None, ge=0, le=1),
    date_from: date | None = None,
    date_to: date | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    items, total = DocumentService(db).list(
        search=search,
        document_type=document_type,
        status=status_filter,
        min_confidence=min_confidence,
        max_confidence=max_confidence,
        date_from=date_from,
        date_to=date_to,
        offset=offset,
        limit=limit,
    )
    return DocumentList(items=items, total=total, offset=offset, limit=limit)


@router.get("/{document_id}", response_model=DocumentRead)
def get_document(document_id: int, db: Session = Depends(get_db)):
    return DocumentService(db).get(document_id)


@router.put("/{document_id}", response_model=DocumentRead)
def update_document(
    document_id: int,
    update: DocumentUpdate,
    db: Session = Depends(get_db),
):
    return DocumentService(db).update(document_id, update)


@router.post("/{document_id}/reprocess", response_model=DocumentRead)
def reprocess_document(
    document_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    settings = request.app.state.settings
    return ProcessingService(
        db,
        request.app.state.ocr_service,
        settings.confidence_threshold,
        request.app.state.document_analyzer,
        request.app.state.vision_document_analyzer,
    ).reprocess(document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: int, db: Session = Depends(get_db)):
    DocumentService(db).delete(document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{document_id}/raw-text", response_model=RawTextResponse)
def get_raw_text(document_id: int, db: Session = Depends(get_db)):
    document = DocumentService(db).get(document_id)
    return RawTextResponse(document_id=document.id, raw_text=document.raw_text)
