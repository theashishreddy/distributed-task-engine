import os
import shutil
from abc import ABC, abstractmethod
from typing import Optional
from app.config import settings

class BaseStorageService(ABC):
    @abstractmethod
    def save_file(self, local_source_path: str, destination_name: str, category: str = "reports") -> str:
        """Persists a file and returns its access identifier or URL."""
        pass

    @abstractmethod
    def get_download_url(self, file_path_or_key: str, expires_in: int = 3600) -> str:
        """Generates a temporary pre-signed URL or direct API download path."""
        pass

    @abstractmethod
    def delete_file(self, file_path_or_key: str) -> bool:
        """Deletes an artifact."""
        pass

class LocalStorageService(BaseStorageService):
    def __init__(self, base_dir: str = settings.LOCAL_STORAGE_DIR):
        self.base_dir = base_dir

    def save_file(self, local_source_path: str, destination_name: str, category: str = "reports") -> str:
        target_dir = os.path.join(self.base_dir, category)
        os.makedirs(target_dir, exist_ok=True)
        dest_path = os.path.join(target_dir, destination_name)
        if os.path.abspath(local_source_path) != os.path.abspath(dest_path):
            shutil.copy2(local_source_path, dest_path)
        return dest_path

    def get_download_url(self, file_path_or_key: str, expires_in: int = 3600) -> str:
        # In local mode, return relative API endpoint for direct streaming
        filename = os.path.basename(file_path_or_key)
        return f"{settings.API_V1_STR}/tasks/download/{filename}"

    def delete_file(self, file_path_or_key: str) -> bool:
        try:
            if os.path.exists(file_path_or_key):
                os.remove(file_path_or_key)
                return True
        except Exception:
            pass
        return False

class S3StorageService(BaseStorageService):
    def __init__(self):
        import boto3
        from botocore.config import Config
        self.s3_client = boto3.client(
            "s3",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
            config=Config(signature_version="s3v4")
        )
        self.bucket = settings.AWS_S3_BUCKET

    def save_file(self, local_source_path: str, destination_name: str, category: str = "reports") -> str:
        s3_key = f"{category}/{destination_name}"
        self.s3_client.upload_file(local_source_path, self.bucket, s3_key)
        return s3_key

    def get_download_url(self, file_path_or_key: str, expires_in: int = settings.S3_URL_EXPIRATION_SECONDS) -> str:
        return self.s3_client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": file_path_or_key},
            ExpiresIn=expires_in
        )

    def delete_file(self, file_path_or_key: str) -> bool:
        try:
            self.s3_client.delete_object(Bucket=self.bucket, Key=file_path_or_key)
            return True
        except Exception:
            return False

def get_storage_service() -> BaseStorageService:
    if settings.STORAGE_BACKEND.upper() == "S3" and settings.AWS_ACCESS_KEY_ID:
        return S3StorageService()
    return LocalStorageService()
