import os
import sys
import time
from pathlib import Path

# Ensure UTF-8 stdout on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app.database import SessionLocal, init_db
from app.models.user import User
from app.models.task import Task
from app.core.security import get_password_hash
from app.tasks.manager import TaskManager

def seed():
    print("[*] Initializing database schema...")
    init_db()
    db = SessionLocal()

    # 1. Create Demo Admin User
    admin_user = db.query(User).filter(User.username == "admin").first()
    if not admin_user:
        admin_user = User(
            email="admin@enterprise.com",
            username="admin",
            hashed_password=get_password_hash("admin123"),
            api_key="sk_live_enterprise_demo_key_99812",
            is_active=True,
            is_superuser=True
        )
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        print(f"[+] Created Admin User: {admin_user.username} (API Key: {admin_user.api_key})")

    # 2. Seed Initial Tasks
    sample_tasks = [
        {
            "type": "PDF_REPORT",
            "name": "Q1 Executive Sales & Anomaly Audit",
            "payload": {"title": "Q1 Executive Sales & Anomaly Audit", "region": "Global"}
        },
        {
            "type": "CSV_PROCESSING",
            "name": "Batch Customer Transaction Stream (50k rows)",
            "payload": {"dataset_name": "customer_txns_stream", "row_count": 50000, "z_score_threshold": 2.5}
        },
        {
            "type": "IMAGE_OPTIMIZATION",
            "name": "E-Commerce Catalog High-Res Image Compression",
            "payload": {"batch_name": "summer_catalog_2026", "image_count": 6, "quality": 85}
        }
    ]

    print("[*] Triggering initial demonstration tasks...")
    for t_data in sample_tasks:
        task = Task(
            user_id=admin_user.id,
            task_type=t_data["type"],
            task_name=t_data["name"],
            status="QUEUED",
            stage="INITIALIZED",
            progress_percentage=0,
            payload=t_data["payload"]
        )
        db.add(task)
        db.commit()
        db.refresh(task)

        # Dispatch execution
        TaskManager.dispatch(task.id, task.task_type, task.payload)
        print(f"   -> Dispatched {task.task_type} (Task ID: {task.id[:8]})")
        time.sleep(0.3)

    db.close()
    print("[SUCCESS] Seed complete! Launch `python scripts/run_local.py` and open http://localhost:8000")

if __name__ == "__main__":
    seed()
