from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.db.schemas import AnalyticsSummary, AnomalyReport, VendorAnalytics
from app.services.analytics_service import AnalyticsService


router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/summary", response_model=AnalyticsSummary)
def analytics_summary(db: Session = Depends(get_db)):
    return AnalyticsService(db).summary()


@router.get("/vendors", response_model=VendorAnalytics)
def vendor_analytics(db: Session = Depends(get_db)):
    return AnalyticsService(db).vendor_analytics()


@router.get("/anomalies", response_model=AnomalyReport)
def anomaly_report(request: Request, db: Session = Depends(get_db)):
    threshold = request.app.state.settings.confidence_threshold
    return AnalyticsService(db).anomalies(confidence_threshold=threshold)
