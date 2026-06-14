from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routes_analytics import router as analytics_router
from app.api.routes_documents import router as documents_router
from app.api.routes_export import router as export_router
from app.api.routes_upload import router as upload_router
from app.core.config import Settings, get_settings
from app.core.exceptions import InvoiceFlowError
from app.core.logging_config import configure_logging
from app.db.database import Base, create_database_engine, create_session_factory
from app.services.ai_extraction_service import (
    DocumentAnalyzer,
    NvidiaExtractionService,
    NvidiaVisionExtractionService,
    VisionDocumentAnalyzer,
)
from app.services.ocr_service import OCREngine, OCRService, TesseractEngine


def create_app(
    settings: Settings | None = None,
    ocr_engine: OCREngine | None = None,
    document_analyzer: DocumentAnalyzer | None = None,
    vision_document_analyzer: VisionDocumentAnalyzer | None = None,
) -> FastAPI:
    configure_logging()
    settings = settings or get_settings()
    settings.ensure_directories()
    engine = create_database_engine(settings.database_url)

    # Import registers all tables on Base metadata.
    from app.db import models  # noqa: F401

    Base.metadata.create_all(engine)
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="OCR, extraction, validation, review, analytics, and export APIs.",
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    app.state.ocr_service = OCRService(
        ocr_engine
        or TesseractEngine(
            settings.ocr_language,
            settings.tesseract_cmd,
            settings.tessdata_dir,
            settings.ocr_page_segmentation_mode,
        )
    )
    app.state.document_analyzer = document_analyzer or NvidiaExtractionService(
        api_key=(settings.nvidia_api_key.get_secret_value() if settings.nvidia_api_key else None),
        model=settings.nvidia_model,
        api_url=settings.nvidia_api_url,
        timeout=settings.nvidia_timeout_seconds,
    )
    app.state.vision_document_analyzer = vision_document_analyzer or NvidiaVisionExtractionService(
        api_key=(settings.nvidia_api_key.get_secret_value() if settings.nvidia_api_key else None),
        model=settings.nvidia_vision_model,
        api_url=settings.nvidia_api_url,
        timeout=settings.nvidia_timeout_seconds,
    )

    @app.exception_handler(InvoiceFlowError)
    async def invoiceflow_exception_handler(
        request: Request,
        error: InvoiceFlowError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=error.status_code,
            content={"error": error.code, "detail": str(error)},
        )

    @app.get("/", tags=["Health"])
    def health() -> dict[str, str]:
        ai_enabled = bool(
            getattr(
                app.state.document_analyzer,
                "enabled",
                document_analyzer is not None,
            )
            or getattr(
                app.state.vision_document_analyzer,
                "enabled",
                vision_document_analyzer is not None,
            )
        )
        return {
            "status": "ok",
            "service": settings.app_name,
            "version": settings.app_version,
            "ai_analysis": "enabled" if ai_enabled else "disabled",
            "ai_text_model": settings.nvidia_model if ai_enabled else "disabled",
            "ai_vision_model": settings.nvidia_vision_model if ai_enabled else "disabled",
        }

    app.include_router(upload_router)
    app.include_router(documents_router)
    app.include_router(analytics_router)
    app.include_router(export_router)
    return app


app = create_app()
