"""
Admin Data Management Router — ChromaDB ingest triggers & stats
Endpoints: /admin/data/...
"""
from fastapi import APIRouter
from server.core.config import settings

router = APIRouter(tags=["Admin — Data"])


@router.post("/data/ingest-events", summary="[Admin] Nạp dữ liệu sự kiện mẫu vào ChromaDB")
def trigger_ingest_events():
    """
    Admin trigger nạp toàn bộ sự kiện mẫu vào ChromaDB collection 'hvnh_events'.
    Dùng để khởi tạo dữ liệu ban đầu hoặc reset dữ liệu demo.
    """
    from server.services.event_ingest import ingest_all_sample_events
    result = ingest_all_sample_events()
    return {
        "message": "Đã nạp dữ liệu sự kiện vào ChromaDB",
        "success": result["success"],
        "failed": result["failed"],
    }


@router.post("/data/ingest-scholarships", summary="[Admin] Nạp dữ liệu học bổng mẫu vào ChromaDB")
def trigger_ingest_scholarships():
    """
    Admin trigger nạp toàn bộ học bổng mẫu vào ChromaDB collection 'hvnh_scholarships'.
    """
    from server.services.scholarship_ingest import ingest_all_sample_scholarships
    result = ingest_all_sample_scholarships()
    return {
        "message": "Đã nạp dữ liệu học bổng vào ChromaDB",
        "success": result["success"],
        "failed": result["failed"],
    }


@router.get("/data/chromadb-stats", summary="[Admin] Xem thống kê ChromaDB collections")
def get_chromadb_stats():
    """
    Trả về số lượng documents trong mỗi ChromaDB collection.
    """
    from server.services.embedding_engine import get_chroma_client

    collections_to_check = [
        (settings.COLLECTION_KNOWLEDGE, "Quy chế & Văn bản"),
        (settings.COLLECTION_EVENTS, "Sự kiện & Hội thảo"),
        (settings.COLLECTION_SCHOLARSHIPS, "Học bổng"),
        (settings.COLLECTION_JOBS, "Tuyển dụng / JD"),
        (settings.COLLECTION_IT_KNOWLEDGE, "Tài liệu học tập CNTT"),
        (settings.COLLECTION_ACADEMIC, "Nguồn đối soát đạo văn"),
    ]

    stats = []
    try:
        client = get_chroma_client()
        for cname, label in collections_to_check:
            try:
                col = client.get_collection(cname)
                count = col.count()
                stats.append({"collection": cname, "label": label, "documents": count, "status": "ok"})
            except Exception:
                stats.append({"collection": cname, "label": label, "documents": 0, "status": "empty"})
    except Exception as e:
        return {"error": f"ChromaDB connection failed: {e}", "stats": []}

    return {"stats": stats, "total_documents": sum(s["documents"] for s in stats)}


from fastapi import UploadFile, File, Form
from typing import Optional

@router.post("/data/pipeline/test", summary="[Admin] Test Data Pipeline: Upload -> Clean -> Chunk -> Embed")
async def test_data_pipeline(
    file: UploadFile = File(...),
    doc_type: str = Form("general"),
    collection: str = Form(settings.COLLECTION_KNOWLEDGE),
):
    """
    Test toàn bộ data pipeline: Extract -> Clean -> Chunk -> Commit.
    Dành cho mục đích debug pipeline và kiểm tra OCR/Regex.
    """
    from server.services.data_pipeline import quick_ingest
    
    file_bytes = await file.read()
    
    result = quick_ingest(
        collection_name=collection,
        source=file.filename,
        doc_type=doc_type,
        raw_bytes=file_bytes,
        filename=file.filename,
    )
    
    return result
