import logging
import asyncio
from concurrent.futures import ThreadPoolExecutor
from app.config import settings
from app.tasks.pdf_report_task import run_pdf_report_generation, generate_pdf_report_task
from app.tasks.csv_processor_task import run_csv_batch_processing, process_csv_batch_task
from app.tasks.image_task import run_image_batch_optimization, optimize_image_batch_task

logger = logging.getLogger(__name__)

# Global thread pool for standalone in-process worker mode
thread_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="task-worker")

class TaskManager:
    """Universal dispatcher coordinating Celery distributed execution and in-process fallback."""

    TASK_RUNNERS = {
        "PDF_REPORT": {
            "sync_runner": run_pdf_report_generation,
            "celery_task": generate_pdf_report_task
        },
        "CSV_PROCESSING": {
            "sync_runner": run_csv_batch_processing,
            "celery_task": process_csv_batch_task
        },
        "IMAGE_OPTIMIZATION": {
            "sync_runner": run_image_batch_optimization,
            "celery_task": optimize_image_batch_task
        }
    }

    @classmethod
    def dispatch(cls, task_id: str, task_type: str, payload: dict) -> bool:
        """Dispatches a task based on execution mode."""
        task_info = cls.TASK_RUNNERS.get(task_type)
        if not task_info:
            logger.error(f"Unknown task type: {task_type}")
            return False

        if settings.TASK_EXECUTION_MODE.upper() == "CELERY":
            try:
                task_info["celery_task"].delay(task_id, payload)
                logger.info(f"[Celery] Enqueued {task_type} task: {task_id}")
                return True
            except Exception as e:
                logger.warning(f"[Celery Broker Offline] Falling back to in-process worker: {e}")

        # Fallback to local background thread worker
        thread_pool.submit(task_info["sync_runner"], task_id, payload)
        logger.info(f"[In-Process Worker] Executing {task_type} task: {task_id}")
        return True

    @classmethod
    def revoke(cls, task_id: str) -> bool:
        """Revokes an active task."""
        if settings.TASK_EXECUTION_MODE.upper() == "CELERY":
            from app.tasks.celery_app import celery_app
            try:
                celery_app.control.revoke(task_id, terminate=True)
                return True
            except Exception as e:
                logger.error(f"Failed to revoke Celery task {task_id}: {e}")
        return True
