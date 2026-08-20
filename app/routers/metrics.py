from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.metrics import SystemMetricsResponse
from app.services.metrics_service import MetricsService

router = APIRouter(prefix="/metrics", tags=["Metrics & Observability"])

@router.get("", response_model=SystemMetricsResponse)
def get_system_metrics(db: Session = Depends(get_db)):
    """Returns cluster health, queue depths, execution throughput, and worker statistics."""
    return MetricsService.get_system_metrics(db)
