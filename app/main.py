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
from app.services.ocr_service import OCREngine, OCRService, TesseractEngine


def create_app(
    settings: Settings | None = None,
    ocr_engine: OCREngine | None = None,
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
        ocr_engine or TesseractEngine(settings.ocr_language, settings.tesseract_cmd)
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
        return {"status": "ok", "service": settings.app_name, "version": settings.app_version}

    app.include_router(upload_router)
    app.include_router(documents_router)
    app.include_router(analytics_router)
    app.include_router(export_router)
    return app


app = create_app()
