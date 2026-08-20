from app.tasks.celery_app import celery_app
from app.tasks.manager import TaskManager
from app.tasks.pdf_report_task import run_pdf_report_generation, generate_pdf_report_task
from app.tasks.csv_processor_task import run_csv_batch_processing, process_csv_batch_task
from app.tasks.image_task import run_image_batch_optimization, optimize_image_batch_task

__all__ = [
    "celery_app", "TaskManager",
    "run_pdf_report_generation", "generate_pdf_report_task",
    "run_csv_batch_processing", "process_csv_batch_task",
    "run_image_batch_optimization", "optimize_image_batch_task"
]
