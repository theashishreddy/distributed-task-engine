from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.task import Task
from app.config import settings

class MetricsService:
    @staticmethod
    def get_system_metrics(db: Session) -> dict:
        total_tasks = db.query(func.count(Task.id)).scalar() or 0
        completed_tasks = db.query(func.count(Task.id)).filter(Task.status == "COMPLETED").scalar() or 0
        failed_tasks = db.query(func.count(Task.id)).filter(Task.status == "FAILED").scalar() or 0
        processing_tasks = db.query(func.count(Task.id)).filter(Task.status == "PROCESSING").scalar() or 0
        queued_tasks = db.query(func.count(Task.id)).filter(Task.status == "QUEUED").scalar() or 0

        # Success rate
        finished = completed_tasks + failed_tasks
        success_rate = round((completed_tasks / finished * 100.0), 1) if finished > 0 else 100.0

        # Average execution time
        avg_exec = db.query(func.avg(Task.execution_time_seconds)).filter(
            Task.status == "COMPLETED",
            Task.execution_time_seconds.isnot(None)
        ).scalar()
        avg_execution_time = round(float(avg_exec), 2) if avg_exec else 0.0

        # Active workers approximation
        active_workers = 4 if settings.TASK_EXECUTION_MODE == "CELERY" else 2

        return {
            "app_name": settings.APP_NAME,
            "environment": settings.ENVIRONMENT,
            "execution_mode": settings.TASK_EXECUTION_MODE,
            "active_workers": active_workers,
            "queue_size": queued_tasks,
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "failed_tasks": failed_tasks,
            "processing_tasks": processing_tasks,
            "queued_tasks": queued_tasks,
            "success_rate_percentage": success_rate,
            "avg_execution_time_seconds": avg_execution_time,
            "storage_backend": settings.STORAGE_BACKEND,
            "system_health": "HEALTHY" if failed_tasks < (total_tasks * 0.1 or 1) else "DEGRADED"
        }
