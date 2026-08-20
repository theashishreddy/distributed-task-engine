import os
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.task import Task
from app.models.user import User
from app.schemas.task import (
    TaskSubmitRequest, TaskSubmitResponse, TaskResponse, TaskListResponse, TaskCancelResponse
)
from app.core.security import get_current_user_optional
from app.core.exceptions import TaskNotFoundException, TaskAlreadyCompletedException
from app.tasks.manager import TaskManager
from app.config import settings

router = APIRouter(prefix="/tasks", tags=["Tasks & Jobs"])

@router.post("/submit", response_model=TaskSubmitResponse, status_code=status.HTTP_202_ACCEPTED)
def submit_task(
    task_in: TaskSubmitRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional)
):
    """Submits a heavy task for asynchronous processing and immediately returns 202 Accepted."""
    task_type = task_in.task_type.upper()
    if task_type not in TaskManager.TASK_RUNNERS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported task_type '{task_in.task_type}'. Valid types: {list(TaskManager.TASK_RUNNERS.keys())}"
        )

    # 1. Create task entry in database
    new_task = Task(
        user_id=current_user.id if current_user else None,
        task_type=task_type,
        task_name=task_in.task_name,
        status="QUEUED",
        stage="ENQUEUED_IN_BROKER",
        progress_percentage=0,
        payload=task_in.payload or {}
    )
    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    # 2. Dispatch to TaskManager (Celery or in-process async pool)
    TaskManager.dispatch(new_task.id, task_type, new_task.payload)

    return {
        "task_id": new_task.id,
        "task_type": new_task.task_type,
        "task_name": new_task.task_name,
        "status": new_task.status,
        "created_at": new_task.created_at,
        "message": "Task accepted and enqueued for background execution.",
        "links": {
            "status_url": f"{settings.API_V1_STR}/tasks/{new_task.id}",
            "cancel_url": f"{settings.API_V1_STR}/tasks/{new_task.id}/cancel",
            "websocket_url": f"/ws/tasks/{new_task.id}"
        }
    }

@router.get("/{task_id}", response_model=TaskResponse)
def get_task_status(task_id: str, db: Session = Depends(get_db)):
    """Retrieves live execution status and results for a specific task."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise TaskNotFoundException(task_id)
    return task

@router.get("", response_model=TaskListResponse)
def list_tasks(
    status_filter: Optional[str] = Query(None, alias="status"),
    task_type: Optional[str] = Query(None, alias="type"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """Lists tasks with optional status and type filtering and pagination."""
    query = db.query(Task)
    if status_filter:
        query = query.filter(Task.status == status_filter.upper())
    if task_type:
        query = query.filter(Task.task_type == task_type.upper())

    total = query.count()
    tasks = query.order_by(Task.created_at.desc()).offset(offset).limit(limit).all()

    return {"total": total, "tasks": tasks}

@router.post("/{task_id}/cancel", response_model=TaskCancelResponse)
def cancel_task(task_id: str, db: Session = Depends(get_db)):
    """Cancels/revokes a queued or running task."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise TaskNotFoundException(task_id)

    if task.status in ["COMPLETED", "FAILED", "REVOKED"]:
        raise TaskAlreadyCompletedException(task_id)

    TaskManager.revoke(task_id)
    task.status = "REVOKED"
    task.stage = "CANCELLED_BY_USER"
    db.commit()

    return {
        "task_id": task.id,
        "status": task.status,
        "message": f"Task {task_id} has been revoked."
    }

@router.post("/{task_id}/retry", response_model=TaskSubmitResponse, status_code=status.HTTP_202_ACCEPTED)
def retry_task(task_id: str, db: Session = Depends(get_db)):
    """Retries a failed or revoked task."""
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise TaskNotFoundException(task_id)

    task.status = "QUEUED"
    task.stage = "RETRYING"
    task.progress_percentage = 0
    task.error_message = None
    task.retry_count += 1
    db.commit()

    TaskManager.dispatch(task.id, task.task_type, task.payload)

    return {
        "task_id": task.id,
        "task_type": task.task_type,
        "task_name": task.task_name,
        "status": task.status,
        "created_at": task.created_at,
        "message": "Task re-enqueued for execution.",
        "links": {
            "status_url": f"{settings.API_V1_STR}/tasks/{task.id}",
            "cancel_url": f"{settings.API_V1_STR}/tasks/{task.id}/cancel",
            "websocket_url": f"/ws/tasks/{task.id}"
        }
    }

@router.get("/download/{filename}")
def download_local_artifact(filename: str):
    """Streams a generated artifact (PDF, CSV, ZIP) directly from local storage."""
    # Look across storage categories
    for category in ["reports", "datasets", "images"]:
        candidate = os.path.join(settings.LOCAL_STORAGE_DIR, category, filename)
        if os.path.exists(candidate):
            media_type = "application/pdf" if filename.endswith(".pdf") else (
                "text/csv" if filename.endswith(".csv") else (
                    "application/zip" if filename.endswith(".zip") else "application/octet-stream"
                )
            )
            return FileResponse(
                path=candidate,
                filename=filename,
                media_type=media_type
            )

    raise HTTPException(status_code=404, detail=f"File '{filename}' not found in storage.")
