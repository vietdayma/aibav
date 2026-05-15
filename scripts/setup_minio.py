import sys
import os

# Ensure the root directory is in the python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server.core.minio_client import minio_client
from server.core.logging_config import setup_logger

logger = setup_logger("script.setup_minio")

def main():
    logger.info("Initializing MinIO Buckets...")
    
    # Define bucket names needed for the Multi-Agent System
    buckets = [
        "scholarships",
        "events",
        "research",
        "regulations", # optionally use this instead of default
        "hvnh-documents"
    ]
    
    for bucket in buckets:
        minio_client.create_bucket_if_not_exists(bucket, make_public=True)
        
    logger.info("MinIO Bucket initialization complete.")

if __name__ == "__main__":
    main()
