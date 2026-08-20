import os
from sqlalchemy.orm import Session
from app.models.task import Task
from app.tasks.pdf_report_task import run_pdf_report_generation
from app.tasks.csv_processor_task import run_csv_batch_processing
from app.tasks.image_task import run_image_batch_optimization

def test_run_pdf_report_worker(db_session: Session):
    task = Task(
        task_type="PDF_REPORT",
        task_name="Worker Direct Test PDF",
        status="QUEUED",
        payload={"title": "Worker Direct Test Report"}
    )
    db_session.add(task)
    db_session.commit()
    db_session.refresh(task)

    result = run_pdf_report_generation(task.id, task.payload)
    assert result is not None
    assert "file_name" in result
    assert result["file_name"].endswith(".pdf")
    assert result["download_url"] is not None

def test_run_csv_batch_worker(db_session: Session):
    task = Task(
        task_type="CSV_PROCESSING",
        task_name="Worker Direct Test CSV",
        status="QUEUED",
        payload={"dataset_name": "test_dataset", "row_count": 500, "z_score_threshold": 2.0}
    )
    db_session.add(task)
    db_session.commit()
    db_session.refresh(task)

    result = run_csv_batch_processing(task.id, task.payload)
    assert result is not None
    assert "file_name" in result
    assert result["file_name"].endswith(".csv")
    assert result["total_rows_processed"] == 500
    assert result["outliers_flagged"] >= 0

def test_run_image_batch_worker(db_session: Session):
    task = Task(
        task_type="IMAGE_OPTIMIZATION",
        task_name="Worker Direct Test Image",
        status="QUEUED",
        payload={"batch_name": "test_batch", "image_count": 2, "quality": 80}
    )
    db_session.add(task)
    db_session.commit()
    db_session.refresh(task)

    result = run_image_batch_optimization(task.id, task.payload)
    assert result is not None
    assert "file_name" in result
    assert result["file_name"].endswith(".zip")
    assert result["images_processed"] == 2
