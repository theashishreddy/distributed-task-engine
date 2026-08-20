import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    APP_NAME: str = "Distributed Task & Report Processing Engine"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"

    # Database
    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/task_engine.db"

    # Redis & Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    TASK_EXECUTION_MODE: str = "IN_PROCESS"  # "CELERY" or "IN_PROCESS" (auto-fallback if Redis offline)

    # Security
    SECRET_KEY: str = "supersecretkey_change_in_production_9b1deb4d3b7d4bad"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Storage
    STORAGE_BACKEND: str = "LOCAL"  # "LOCAL" or "S3"
    LOCAL_STORAGE_DIR: str = str(BASE_DIR / "storage")
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-east-1"
    AWS_S3_BUCKET: str = "enterprise-task-reports"
    S3_URL_EXPIRATION_SECONDS: int = 3600

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()

# Ensure local storage directory exists
os.makedirs(settings.LOCAL_STORAGE_DIR, exist_ok=True)
os.makedirs(os.path.join(settings.LOCAL_STORAGE_DIR, "reports"), exist_ok=True)
os.makedirs(os.path.join(settings.LOCAL_STORAGE_DIR, "datasets"), exist_ok=True)
os.makedirs(os.path.join(settings.LOCAL_STORAGE_DIR, "images"), exist_ok=True)
