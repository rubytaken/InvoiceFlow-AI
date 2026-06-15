from fastapi import APIRouter, Depends, File, Request, UploadFile, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.db.schemas import BatchUploadItem, BatchUploadResult, DocumentRead
from app.services.file_service import FileService
from app.services.processing_service import ProcessingService


router = APIRouter(prefix="/api", tags=["Document processing"])


async def _process_single(request: Request, db: Session, file: UploadFile) -> DocumentRead:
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
        ).process(
            file.filename or path.name,
            path,
            file.content_type or "application/octet-stream",
        )
    except Exception:
        if path.exists():
            path.unlink()
        raise


@router.post("/upload", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    return await _process_single(request, db, file)


@router.post(
    "/upload/batch",
    response_model=BatchUploadResult,
    status_code=status.HTTP_201_CREATED,
)
async def upload_documents_batch(
    request: Request,
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    items: list[BatchUploadItem] = []
    for file in files:
        filename = file.filename or "document"
        try:
            document = await _process_single(request, db, file)
            items.append(
                BatchUploadItem(filename=filename, success=True, document=document)
            )
        except Exception as error:  # noqa: BLE001 - per-file isolation is intentional
            detail = getattr(error, "message", None) or str(error) or error.__class__.__name__
            items.append(BatchUploadItem(filename=filename, success=False, error=detail))

    succeeded = sum(1 for item in items if item.success)
    return BatchUploadResult(
        total=len(items),
        succeeded=succeeded,
        failed=len(items) - succeeded,
        items=items,
    )
