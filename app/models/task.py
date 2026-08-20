import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, DateTime, Text, JSON, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class Task(Base):
    __tablename__ = "tasks"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    task_type = Column(String(50), nullable=False, index=True)  # PDF_REPORT, CSV_PROCESSING, IMAGE_OPTIMIZATION
    task_name = Column(String(150), nullable=False)
    status = Column(String(30), default="QUEUED", index=True)   # QUEUED, PROCESSING, COMPLETED, FAILED, REVOKED
    progress_percentage = Column(Integer, default=0)
    stage = Column(String(100), default="INITIALIZING")
    
    # Execution parameters & Payload
    payload = Column(JSON, default=dict)
    result_data = Column(JSON, default=dict)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    worker_id = Column(String(100), nullable=True)
    
    # Generated File Artifacts
    file_path = Column(String(500), nullable=True)
    file_name = Column(String(255), nullable=True)
    file_size_bytes = Column(Integer, nullable=True)
    download_url = Column(String(1000), nullable=True)
    
    # Timestamps & Metrics
    execution_time_seconds = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", backref="tasks")

    def __repr__(self):
        return f"<Task {self.id} [{self.task_type}] Status: {self.status}>"
