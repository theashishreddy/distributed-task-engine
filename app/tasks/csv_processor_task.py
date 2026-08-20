import os
import time
from datetime import datetime
import pandas as pd
import numpy as np
from app.tasks.celery_app import celery_app
from app.database import SessionLocal
from app.models.task import Task
from app.services.storage_service import get_storage_service

def run_csv_batch_processing(task_id: str, payload: dict, update_callback=None) -> dict:
    """Core logic to process large CSV datasets and perform outlier analysis."""
    db = SessionLocal()
    start_time = time.time()
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return {"error": "Task not found"}

        # 1. State: 10% Initializing dataset
        task.status = "PROCESSING"
        task.stage = "GENERATING_RAW_DATASET"
        task.progress_percentage = 10
        task.started_at = datetime.utcnow()
        db.commit()
        if update_callback:
            update_callback(10, "GENERATING_RAW_DATASET")

        row_count = payload.get("row_count", 50000)
        z_threshold = payload.get("z_score_threshold", 2.5)

        # Generate realistic transaction DataFrame
        np.random.seed(42)
        categories = ["Electronics", "Fashion", "Groceries", "Home", "Automotive"]
        regions = ["North America", "Europe", "Asia-Pacific", "Latin America"]

        df = pd.DataFrame({
            "transaction_id": [f"TXN-{100000 + i}" for i in range(row_count)],
            "timestamp": pd.date_range(start="2025-01-01", periods=row_count, freq="10s"),
            "category": np.random.choice(categories, size=row_count),
            "region": np.random.choice(regions, size=row_count),
            "amount": np.random.exponential(scale=120.0, size=row_count) + 5.0,
            "quantity": np.random.randint(1, 8, size=row_count),
            "discount": np.random.choice([0.0, 0.05, 0.10, 0.15, 0.20], size=row_count, p=[0.5, 0.2, 0.15, 0.1, 0.05])
        })
        time.sleep(0.5)

        # 2. State: 40% Data Cleaning & Normalization
        task.stage = "CLEANING_AND_TRANSFORMING"
        task.progress_percentage = 40
        db.commit()
        if update_callback:
            update_callback(40, "CLEANING_AND_TRANSFORMING")

        df["net_revenue"] = df["amount"] * df["quantity"] * (1 - df["discount"])
        time.sleep(0.6)

        # 3. State: 70% Anomaly & Outlier Detection via Z-Scores
        task.stage = "CALCULATING_STATISTICAL_ZSCORES"
        task.progress_percentage = 70
        db.commit()
        if update_callback:
            update_callback(70, "CALCULATING_STATISTICAL_ZSCORES")

        mean_amt = df["amount"].mean()
        std_amt = df["amount"].std()
        df["z_score"] = (df["amount"] - mean_amt) / std_amt
        outliers_df = df[df["z_score"].abs() > z_threshold]
        outliers_count = len(outliers_df)

        # Group by category
        summary_df = df.groupby(["category", "region"]).agg(
            total_transactions=("transaction_id", "count"),
            total_revenue=("net_revenue", "sum"),
            avg_order_value=("net_revenue", "mean"),
            max_transaction=("amount", "max"),
            outlier_count=("z_score", lambda x: (x.abs() > z_threshold).sum())
        ).reset_index()

        time.sleep(0.6)

        # 4. State: 90% Exporting CSV Artifact
        task.stage = "WRITING_EXPORT_CSV"
        task.progress_percentage = 90
        db.commit()
        if update_callback:
            update_callback(90, "WRITING_EXPORT_CSV")

        storage = get_storage_service()
        export_filename = f"Aggregated_Metrics_{task_id[:8]}_{int(time.time())}.csv"
        temp_csv_path = os.path.join(storage.base_dir if hasattr(storage, "base_dir") else "./storage", "datasets", export_filename)
        os.makedirs(os.path.dirname(temp_csv_path), exist_ok=True)
        summary_df.to_csv(temp_csv_path, index=False)

        saved_path_or_key = storage.save_file(temp_csv_path, export_filename, category="datasets")
        download_url = storage.get_download_url(saved_path_or_key)
        file_size = os.path.getsize(temp_csv_path) if os.path.exists(temp_csv_path) else 0

        # 5. Complete
        duration = round(time.time() - start_time, 2)
        task.status = "COMPLETED"
        task.stage = "SUCCESS"
        task.progress_percentage = 100
        task.file_path = saved_path_or_key
        task.file_name = export_filename
        task.file_size_bytes = file_size
        task.download_url = download_url
        task.execution_time_seconds = duration
        task.completed_at = datetime.utcnow()
        task.result_data = {
            "file_name": export_filename,
            "file_size_bytes": file_size,
            "duration_seconds": duration,
            "download_url": download_url,
            "total_rows_processed": int(row_count),
            "outliers_flagged": int(outliers_count),
            "total_net_revenue": float(round(df["net_revenue"].sum(), 2)),
            "avg_transaction": float(round(mean_amt, 2))
        }
        db.commit()
        if update_callback:
            update_callback(100, "SUCCESS")

        return task.result_data

    except Exception as e:
        db.rollback()
        task = db.query(Task).filter(Task.id == task_id).first()
        if task:
            task.status = "FAILED"
            task.stage = "ERROR"
            task.error_message = str(e)
            task.execution_time_seconds = round(time.time() - start_time, 2)
            task.completed_at = datetime.utcnow()
            db.commit()
        raise e
    finally:
        db.close()

@celery_app.task(bind=True, max_retries=3, default_retry_delay=5)
def process_csv_batch_task(self, task_id: str, payload: dict):
    """Celery background worker entry point."""
    def update_celery_state(progress, stage):
        self.update_state(state="PROGRESS", meta={"progress": progress, "stage": stage})

    return run_csv_batch_processing(task_id, payload, update_callback=update_celery_state)
