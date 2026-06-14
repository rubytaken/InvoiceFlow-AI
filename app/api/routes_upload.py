from fastapi import APIRouter, Depends, File, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.db.schemas import DocumentRead
from app.services.file_service import FileService
from app.services.processing_service import ProcessingService


router = APIRouter(prefix="/api", tags=["Document processing"])


@router.post("/upload", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    settings = request.app.state.settings
    content = await file.read(settings.max_upload_bytes + 1)
    path = FileService(settings.upload_dir, settings.max_upload_bytes).save(
        file.filename or "document",
        file.content_type,
        content,
    )
    try:
        return ProcessingService(
            db,
            request.app.state.ocr_service,
            settings.confidence_threshold,
            request.app.state.document_analyzer,
            request.app.state.vision_document_analyzer,
        ).process(file.filename or path.name, path, file.content_type or "application/octet-stream")
    except Exception:
        if path.exists():
            path.unlink()
        raise
