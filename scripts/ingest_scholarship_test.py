import sys
import os
from datetime import datetime

# Ensure the root directory is in the python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server.services.embedding_engine import ingest_text_to_collection
from server.core.logging_config import setup_logger

logger = setup_logger("script.ingest_scholarship")

# Define the new collection for scholarships
COLLECTION_SCHOLARSHIPS = "hvnh_scholarships"

def main():
    logger.info("Starting manual ingestion for test scholarship data...")
    
    # 1. Setup Mock Test Data (Simulating what you'd get from a crawler or Admin UI)
    test_scholarship = {
        "title": "Học bổng Đại học Mỹ - Hỗ trợ tài chính toàn phần",
        "content": """
        Chương trình học bổng Mỹ dành cho sinh viên xuất sắc có thành tích học tập tốt và tham gia hoạt động ngoại khóa.
        Học bổng bao gồm toàn bộ học phí, sinh hoạt phí và vé máy bay khứ hồi.
        Yêu cầu:
        - GPA >= 3.5/4.0
        - IELTS >= 7.0 hoặc TOEFL iBT >= 90
        - Bài luận cá nhân (Personal Statement)
        - Thư giới thiệu từ giảng viên
        Hạn nộp hồ sơ: 30/08/2026.
        Cơ hội vươn ra biển lớn dành cho các bạn sinh viên!
        """,
        "source": "https://example-us-scholarship.com",
        # **Crucial piece**: linking the image uploaded by the user to the MinIO `scholarships` bucket
        # Note: Using the filename the user mentioned in chat.
        "image_url": "http://14.225.222.234:9005/scholarships/quyhocbongmy_test.png",
        "doc_type": "scholarship"
    }
    
    # 2. Add extra metadata for the ChromaDB chunks
    extra_metadata = {
        "title": test_scholarship["title"],
        "doc_type": test_scholarship["doc_type"],
        # Save image URL directly in Chroma metadata so the Agent can retrieve it later
        "image_url": test_scholarship["image_url"],
        "ingested_at": datetime.now().isoformat()
    }
    
    logger.info(f"Ingesting scholarship: {test_scholarship['title']}")
    
    # 3. Call the embedding engine pipeline
    chunks_indexed = ingest_text_to_collection(
        collection_name=COLLECTION_SCHOLARSHIPS,
        text=test_scholarship["content"],
        source=test_scholarship["source"],
        extra_metadata=extra_metadata
    )
    
    if chunks_indexed > 0:
        logger.info(f"Successfully indexed {chunks_indexed} chunks for {test_scholarship['title']} to {COLLECTION_SCHOLARSHIPS}.")
    else:
        logger.error("Failed to index scholarship data.")

if __name__ == "__main__":
    main()
