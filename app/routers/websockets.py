import asyncio
from typing import Dict, Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.task import Task
from app.services.metrics_service import MetricsService

router = APIRouter(tags=["WebSockets"])

class ConnectionManager:
    def __init__(self):
        self.task_subscribers: Dict[str, Set[WebSocket]] = {}
        self.dashboard_subscribers: Set[WebSocket] = set()

    async def connect_task(self, task_id: str, websocket: WebSocket):
        await websocket.accept()
        if task_id not in self.task_subscribers:
            self.task_subscribers[task_id] = set()
        self.task_subscribers[task_id].add(websocket)

    def disconnect_task(self, task_id: str, websocket: WebSocket):
        if task_id in self.task_subscribers and websocket in self.task_subscribers[task_id]:
            self.task_subscribers[task_id].remove(websocket)
            if not self.task_subscribers[task_id]:
                del self.task_subscribers[task_id]

    async def connect_dashboard(self, websocket: WebSocket):
        await websocket.accept()
        self.dashboard_subscribers.add(websocket)

    def disconnect_dashboard(self, websocket: WebSocket):
        if websocket in self.dashboard_subscribers:
            self.dashboard_subscribers.remove(websocket)

manager = ConnectionManager()

@router.websocket("/ws/tasks/{task_id}")
async def websocket_task_progress(websocket: WebSocket, task_id: str):
    """Streams live progress updates for a specific task over WebSockets."""
    await manager.connect_task(task_id, websocket)
    try:
        while True:
            db: Session = SessionLocal()
            try:
                task = db.query(Task).filter(Task.id == task_id).first()
                if task:
                    data = {
                        "task_id": task.id,
                        "status": task.status,
                        "progress": task.progress_percentage,
                        "stage": task.stage,
                        "error": task.error_message,
                        "download_url": task.download_url,
                        "duration": task.execution_time_seconds
                    }
                    await websocket.send_json(data)
                    if task.status in ["COMPLETED", "FAILED", "REVOKED"]:
                        break
            finally:
                db.close()
            await asyncio.sleep(0.5)
    except WebSocketDisconnect:
        manager.disconnect_task(task_id, websocket)
    except Exception:
        manager.disconnect_task(task_id, websocket)

@router.websocket("/ws/dashboard")
async def websocket_dashboard_telemetry(websocket: WebSocket):
    """Streams periodic cluster health and top recent tasks to the dashboard."""
    await manager.connect_dashboard(websocket)
    try:
        while True:
            db: Session = SessionLocal()
            try:
                metrics = MetricsService.get_system_metrics(db)
                recent_tasks = db.query(Task).order_by(Task.created_at.desc()).limit(10).all()
                task_list = [{
                    "id": t.id,
                    "task_type": t.task_type,
                    "task_name": t.task_name,
                    "status": t.status,
                    "progress": t.progress_percentage,
                    "stage": t.stage,
                    "file_name": t.file_name,
                    "download_url": t.download_url,
                    "execution_time_seconds": t.execution_time_seconds,
                    "created_at": t.created_at.strftime("%Y-%m-%d %H:%M:%S") if t.created_at else ""
                } for t in recent_tasks]

                await websocket.send_json({
                    "metrics": metrics,
                    "tasks": task_list
                })
            finally:
                db.close()
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        manager.disconnect_dashboard(websocket)
    except Exception:
        manager.disconnect_dashboard(websocket)
