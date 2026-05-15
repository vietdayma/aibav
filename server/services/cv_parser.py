import io
from fastapi import UploadFile
from server.core.logging_config import setup_logger
from server.services.file_parser import extract_text_from_bytes
from server.services.data_cleaner import clean_text_to_markdown_with_llm
from server.services.embedding_engine import ingest_text_to_collection, COLLECTION_CV_CACHE

logger = setup_logger("service.cv_parser")

async def parse_cv_from_file(file: UploadFile) -> str:
    """
    Đọc và trích xuất text từ CV, làm sạch bằng AI và index vào ChromaDB.
    Hỗ trợ: PDF (OCR/Table), DOCX, Ảnh.
    """
    logger.info(f"[CV Parser] Processing file: {file.filename}")
    
    try:
        file_bytes = await file.read()
        
        # 1. Trích xuất text thô (có OCR nếu là ảnh/scan)
        result = extract_text_from_bytes(file_bytes, file.filename)
        raw_text = result.get("text", "")
        
        if not raw_text.strip():
            return "[⚠️ HỆ THỐNG CẢNH BÁO: Không thể trích xuất nội dung từ file này.]"
            
        # 2. Làm sạch bằng LLM (Chuyển thành Markdown có cấu trúc chuẩn)
        # Đây là bước "tối ưu" để Agent đọc hiểu tốt nhất
        logger.info(f"[CV Parser] Cleaning text with AI for {file.filename}...")
        clean_markdown = clean_text_to_markdown_with_llm(raw_text, doc_type="cv")
        
        if not clean_markdown or "ERROR_NO_CORE_CONTENT" in clean_markdown:
            logger.warning("[CV Parser] AI cleaning failed or empty result, fallback to raw")
            clean_markdown = raw_text
            
        # 3. Index vào Embedding Engine (ChromaDB) để "tối ưu" khả năng đọc/tra cứu
        try:
            chunks_indexed = ingest_text_to_collection(
                collection_name=COLLECTION_CV_CACHE,
                text=clean_markdown,
                source=file.filename,
                extra_metadata={"doc_type": "cv"}
            )
            logger.info(f"[CV Parser] Indexed {chunks_indexed} chunks to {COLLECTION_CV_CACHE}")
        except Exception as embed_err:
            logger.error(f"[CV Parser] Embedding failed: {embed_err}")
            # Không chặn luồng chính nếu embedding lỗi
            
        # 4. Upload file vật lý lên MinIO để lấy link Public (cho n8n dùng gửi mail)
        try:
            from server.core.minio_client import minio_client
            file_url = minio_client.upload_bytes("user-cv-cache", file.filename, file_bytes, content_type=file.content_type)
            if file_url:
                clean_markdown += f"\n\n[HỆ THỐNG GHI CHÚ: Dưới đây là link gốc trỏ tới file CV vật lý của ứng viên: {file_url} . Nếu bạn gọi tool gửi Email, bạn BẮT BUỘC phải đính kèm đường link này vào cuối Email để HR tải về.]"
        except Exception as upload_err:
            logger.error(f"[CV Parser] MinIO upload failed: {upload_err}")

        logger.info(f"[CV Parser] Finished. Extracted {len(clean_markdown)} chars.")
        return clean_markdown

    except Exception as e:
        logger.error(f"[CV Parser] Failed for {file.filename}: {e}")
        return f"[⚠️ HỆ THỐNG CẢNH BÁO: Lỗi xử lý file CV ({str(e)}).]"
