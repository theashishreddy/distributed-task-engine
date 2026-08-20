from typing import Dict, Any, List
from pydantic import BaseModel

class SystemMetricsResponse(BaseModel):
    app_name: str
    environment: str
    execution_mode: str
    active_workers: int
    queue_size: int
    total_tasks: int
    completed_tasks: int
    failed_tasks: int
    processing_tasks: int
    queued_tasks: int
    success_rate_percentage: float
    avg_execution_time_seconds: float
    storage_backend: str
    system_health: str
