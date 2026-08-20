from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict

class PDFReportPayload(BaseModel):
    title: str = Field(default="Executive Sales & Performance Audit", description="Report title")
    start_date: str = Field(default="2025-01-01", description="Start date (YYYY-MM-DD)")
    end_date: str = Field(default="2025-12-31", description="End date (YYYY-MM-DD)")
    region: str = Field(default="Global", description="Target region (Global, North America, Europe, APAC)")
    include_charts: bool = Field(default=True, description="Generate dynamic visual charts")
    anomaly_detection: bool = Field(default=True, description="Run statistical anomaly detection")

class CSVProcessingPayload(BaseModel):
    dataset_name: str = Field(default="customer_transactions_sample", description="Dataset identifier")
    row_count: int = Field(default=50000, ge=100, le=500000, description="Simulated or parsed row count")
    z_score_threshold: float = Field(default=2.5, description="Z-score threshold for outlier detection")
    aggregate_columns: List[str] = Field(default=["amount", "quantity", "discount"], description="Columns to aggregate")

class ImageOptimizationPayload(BaseModel):
    batch_name: str = Field(default="product_gallery_assets", description="Batch asset label")
    image_count: int = Field(default=10, ge=1, le=50, description="Number of sample images to generate and optimize")
    target_width: int = Field(default=800, description="Output image width")
    quality: int = Field(default=85, ge=10, le=100, description="JPEG compression quality")
    apply_watermark: bool = Field(default=True, description="Add enterprise watermark overlay")

class TaskSubmitRequest(BaseModel):
    task_type: str = Field(..., description="PDF_REPORT | CSV_PROCESSING | IMAGE_OPTIMIZATION")
    task_name: str = Field(..., description="Human-readable task label")
    payload: Dict[str, Any] = Field(default_factory=dict, description="Task specific parameter payload")

class TaskSubmitResponse(BaseModel):
    task_id: str
    task_type: str
    task_name: str
    status: str
    created_at: datetime
    message: str
    links: Dict[str, str]

class TaskResponse(BaseModel):
    id: str
    user_id: Optional[str] = None
    task_type: str
    task_name: str
    status: str
    progress_percentage: int
    stage: str
    payload: Dict[str, Any]
    result_data: Dict[str, Any]
    error_message: Optional[str] = None
    retry_count: int
    worker_id: Optional[str] = None
    file_name: Optional[str] = None
    file_size_bytes: Optional[int] = None
    download_url: Optional[str] = None
    execution_time_seconds: Optional[float] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class TaskListResponse(BaseModel):
    total: int
    tasks: List[TaskResponse]

class TaskCancelResponse(BaseModel):
    task_id: str
    status: str
    message: str
