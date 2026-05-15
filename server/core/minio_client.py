import json
from minio import Minio
from minio.error import S3Error
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("core.minio")

class MinioManager:
    def __init__(self):
        self.client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE
        )
        logger.info(f"Initialized MinIO client pointing to {settings.MINIO_ENDPOINT}")

    def create_bucket_if_not_exists(self, bucket_name: str, make_public: bool = True):
        try:
            if not self.client.bucket_exists(bucket_name):
                self.client.make_bucket(bucket_name)
                logger.info(f"[MinIO] Created new bucket: '{bucket_name}'")
                
                if make_public:
                    self.set_bucket_public(bucket_name)
            else:
                logger.debug(f"[MinIO] Bucket '{bucket_name}' already exists.")
        except S3Error as e:
            logger.error(f"[MinIO] Error creating bucket '{bucket_name}': {e}")

    def set_bucket_public(self, bucket_name: str):
        policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"AWS": ["*"]},
                    "Action": ["s3:GetObject"],
                    "Resource": [f"arn:aws:s3:::{bucket_name}/*"]
                }
            ]
        }
        try:
            self.client.set_bucket_policy(bucket_name, json.dumps(policy))
            logger.info(f"[MinIO] Set bucket '{bucket_name}' to public read access.")
        except S3Error as e:
            logger.error(f"[MinIO] Error setting bucket policy for '{bucket_name}': {e}")

    def upload_file(self, bucket_name: str, object_name: str, file_path: str, content_type: str = "application/octet-stream"):
        import time
        self.create_bucket_if_not_exists(bucket_name)
        for attempt in range(3):
            try:
                self.client.fput_object(
                    bucket_name, object_name, file_path, content_type=content_type
                )
                logger.info(f"[MinIO] Uploaded {file_path} to {bucket_name}/{object_name}")
                protocol = "https" if settings.MINIO_SECURE else "http"
                return f"{protocol}://{settings.MINIO_ENDPOINT}/{bucket_name}/{object_name}"
            except S3Error as e:
                logger.error(f"[MinIO] Error uploading {file_path} (Attempt {attempt+1}/3): {e}")
                if attempt == 2:
                    return None
                time.sleep(1 * (attempt + 1))
        return None

    def upload_bytes(self, bucket_name: str, object_name: str, data: bytes, content_type: str = "application/octet-stream") -> str | None:
        """Upload từ bytes (dùng cho FastAPI UploadFile) — không cần lưu temp file."""
        import io
        import time
        self.create_bucket_if_not_exists(bucket_name)
        for attempt in range(3):
            try:
                self.client.put_object(
                    bucket_name,
                    object_name,
                    data=io.BytesIO(data),
                    length=len(data),
                    content_type=content_type,
                )
                protocol = "https" if settings.MINIO_SECURE else "http"
                url = f"{protocol}://{settings.MINIO_ENDPOINT}/{bucket_name}/{object_name}"
                logger.info(f"[MinIO] upload_bytes → {bucket_name}/{object_name} ({len(data)} bytes)")
                return url
            except S3Error as e:
                logger.error(f"[MinIO] Error upload_bytes {object_name} (Attempt {attempt+1}/3): {e}")
                if attempt == 2:
                    return None
                time.sleep(1 * (attempt + 1))
        return None

# Singleton instance
minio_client = MinioManager()
