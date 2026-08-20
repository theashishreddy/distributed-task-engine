import os
import time
import zipfile
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from app.tasks.celery_app import celery_app
from app.database import SessionLocal
from app.models.task import Task
from app.services.storage_service import get_storage_service

def run_image_batch_optimization(task_id: str, payload: dict, update_callback=None) -> dict:
    """Core logic to optimize and watermark a batch of images asynchronously."""
    db = SessionLocal()
    start_time = time.time()
    try:
        task = db.query(Task).filter(Task.id == task_id).first()
        if not task:
            return {"error": "Task not found"}

        image_count = payload.get("image_count", 10)
        target_width = payload.get("target_width", 800)
        quality = payload.get("quality", 85)
        apply_watermark = payload.get("apply_watermark", True)

        storage = get_storage_service()
        task_img_dir = os.path.join(storage.base_dir if hasattr(storage, "base_dir") else "./storage", "images", task_id)
        os.makedirs(task_img_dir, exist_ok=True)

        # 1. Generate and process images iteratively
        processed_files = []
        for idx in range(image_count):
            progress = int((idx / image_count) * 80) + 10
            task.status = "PROCESSING"
            task.stage = f"PROCESSING_IMAGE_{idx+1}_OF_{image_count}"
            task.progress_percentage = progress
            db.commit()
            if update_callback:
                update_callback(progress, task.stage)

            # Create synthetic test image
            img = Image.new("RGB", (1200, 800), color=(30 + idx * 20, 50 + idx * 15, 90 + idx * 10))
            draw = ImageDraw.Draw(img)
            
            # Draw decorative shapes
            draw.rectangle([50, 50, 1150, 750], outline="white", width=4)
            draw.text((100, 100), f"Enterprise Asset #{idx + 1}", fill="white")
            
            if apply_watermark:
                draw.text((100, 700), "CONFIDENTIAL - DISTRIBUTED TASK ENGINE", fill=(200, 200, 200))

            # Resize & optimize
            ratio = target_width / 1200.0
            target_height = int(800 * ratio)
            resized = img.resize((target_width, target_height), Image.Resampling.LANCZOS)
            
            out_filename = f"asset_{idx + 1:02d}.jpg"
            out_filepath = os.path.join(task_img_dir, out_filename)
            resized.save(out_filepath, "JPEG", quality=quality, optimize=True)
            processed_files.append(out_filepath)
            time.sleep(0.1)

        # 2. Package into a zip archive
        task.stage = "PACKAGING_ZIP_ARCHIVE"
        task.progress_percentage = 90
        db.commit()
        if update_callback:
            update_callback(90, "PACKAGING_ZIP_ARCHIVE")

        zip_filename = f"Optimized_Assets_{task_id[:8]}_{int(time.time())}.zip"
        zip_filepath = os.path.join(storage.base_dir if hasattr(storage, "base_dir") else "./storage", "images", zip_filename)
        with zipfile.ZipFile(zip_filepath, "w", zipfile.ZIP_DEFLATED) as zipf:
            for f in processed_files:
                zipf.write(f, os.path.basename(f))

        saved_path_or_key = storage.save_file(zip_filepath, zip_filename, category="images")
        download_url = storage.get_download_url(saved_path_or_key)
        file_size = os.path.getsize(zip_filepath) if os.path.exists(zip_filepath) else 0

        # Clean up loose images
        for f in processed_files:
            if os.path.exists(f):
                os.remove(f)
        if os.path.exists(task_img_dir):
            try:
                os.rmdir(task_img_dir)
            except Exception:
                pass

        # 3. Complete
        duration = round(time.time() - start_time, 2)
        task.status = "COMPLETED"
        task.stage = "SUCCESS"
        task.progress_percentage = 100
        task.file_path = saved_path_or_key
        task.file_name = zip_filename
        task.file_size_bytes = file_size
        task.download_url = download_url
        task.execution_time_seconds = duration
        task.completed_at = datetime.utcnow()
        task.result_data = {
            "file_name": zip_filename,
            "file_size_bytes": file_size,
            "duration_seconds": duration,
            "download_url": download_url,
            "images_processed": image_count,
            "target_resolution": f"{target_width}x{target_height}"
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
def optimize_image_batch_task(self, task_id: str, payload: dict):
    """Celery background worker entry point."""
    def update_celery_state(progress, stage):
        self.update_state(state="PROGRESS", meta={"progress": progress, "stage": stage})

    return run_image_batch_optimization(task_id, payload, update_callback=update_celery_state)
