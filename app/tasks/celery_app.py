import os
from celery import Celery
from app.config import settings

celery_app = Celery(
    "distributed_tasks",
    broker=settings.REDIS_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.pdf_report_task",
        "app.tasks.csv_processor_task",
        "app.tasks.image_task"
    ]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_routes={
        "app.tasks.pdf_report_task.*": {"queue": "reports"},
        "app.tasks.csv_processor_task.*": {"queue": "data"},
        "app.tasks.image_task.*": {"queue": "media"},
    }
)
