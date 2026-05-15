"""
ChromaDB Sync Service — Đồng bộ dữ liệu từ PostgreSQL → ChromaDB.

Mục đích:
  Khi Admin tạo/sửa/xóa Sự kiện hoặc Học bổng qua Admin Portal,
  service này đảm bảo dữ liệu được index vào ChromaDB vector store
  để các AI Agent có thể tìm thấy ngay lập tức qua RAG search.

Luồng dữ liệu:
  Admin Portal → admin_router.py → PostgreSQL (CRUD)
                                 → chromadb_sync.py → ChromaDB (Vector Index)

Được gọi bởi: admin_router.py (sau mỗi POST/PATCH/DELETE)
"""
import hashlib
from server.services.embedding_engine import (
    ingest_text_to_collection,
    get_chroma_client,
    get_or_create_collection,
)
from server.core.logging_config import setup_logger
from server.core.config import settings

logger = setup_logger("service.chromadb_sync")

# ── Collection names ──────────────────────────────────────────────────────
COLLECTION_EVENTS = settings.COLLECTION_EVENTS
COLLECTION_SCHOLARSHIPS = settings.COLLECTION_SCHOLARSHIPS


# ══════════════════════════════════════════════════════════════════════════
# EVENT SYNC
# ══════════════════════════════════════════════════════════════════════════

def sync_event_to_chromadb(event) -> dict:
    """
    Đồng bộ một sự kiện (Event model) vào ChromaDB collection 'hvnh_events'.
    
    Xây dựng full-text mô tả từ các trường của Event model,
    sau đó gọi ingest_text_to_collection() để clean → chunk → embed → upsert.
    
    Args:
        event: SQLAlchemy Event model instance
        
    Returns:
        dict: {"event_id": str, "chunks": int, "status": "ok" | "error"}
    """
    try:
        event_id = event.event_id or f"evt_{str(event.id)[:8]}"
        title = event.name or "Sự kiện"
        
        # Xây dựng full-text mô tả sự kiện cho embedding
        parts = [f"# {title}"]
        if event.description:
            parts.append(event.description)
        if event.location:
            parts.append(f"Địa điểm: {event.location}")
        if event.start_date:
            parts.append(f"Thời gian: {event.start_date.strftime('%d/%m/%Y %H:%M')}")
        if event.point_reward:
            parts.append(f"Điểm rèn luyện: {event.point_reward} điểm")
            
        full_text = "\n\n".join(parts)
        
        extra_metadata = {
            "event_id": event_id,
            "title": title,
            "event_type": "Sự kiện",
            "event_date": event.start_date.strftime("%d/%m/%Y") if event.start_date else "",
            "location": event.location or "",
            "rl_points": str(event.point_reward or 0),
            "image_url": event.image_url or "",
            "is_external": "False",
            "doc_type": "event",
        }
        
        chunks = ingest_text_to_collection(
            collection_name=COLLECTION_EVENTS,
            text=full_text,
            source=f"admin_event_{event_id}",
            extra_metadata=extra_metadata,
            chunk_size=900,
            chunk_overlap=80,
        )
        
        logger.info(f"[ChromaSync] Event '{title}' → {chunks} chunks indexed")
        return {"event_id": event_id, "chunks": chunks, "status": "ok"}
        
    except Exception as e:
        logger.error(f"[ChromaSync] Event sync error: {e}")
        return {"event_id": getattr(event, 'event_id', ''), "chunks": 0, "status": "error", "error": str(e)}


def delete_event_from_chromadb(event_id: str) -> dict:
    """
    Xóa tất cả chunks liên quan đến event_id khỏi ChromaDB.
    
    Args:
        event_id: ID định danh sự kiện (vd: evt_wfis_2026)
    """
    try:
        client = get_chroma_client()
        col = get_or_create_collection(client, COLLECTION_EVENTS)
        
        # Xóa theo metadata filter: source chứa event_id
        existing = col.get(
            where={"event_id": event_id},
            include=["metadatas"],
        )
        
        if existing and existing.get("ids"):
            col.delete(ids=existing["ids"])
            count = len(existing["ids"])
            logger.info(f"[ChromaSync] Deleted {count} chunks for event '{event_id}'")
            return {"deleted": count, "status": "ok"}
        
        logger.info(f"[ChromaSync] No chunks found for event '{event_id}'")
        return {"deleted": 0, "status": "ok"}
        
    except Exception as e:
        logger.error(f"[ChromaSync] Delete event error: {e}")
        return {"deleted": 0, "status": "error", "error": str(e)}


# ══════════════════════════════════════════════════════════════════════════
# SCHOLARSHIP SYNC
# ══════════════════════════════════════════════════════════════════════════

def sync_scholarship_to_chromadb(scholarship) -> dict:
    """
    Đồng bộ một học bổng (Scholarship model) vào ChromaDB 'hvnh_scholarships'.
    
    Args:
        scholarship: SQLAlchemy Scholarship model instance
        
    Returns:
        dict: {"scholarship_id": str, "chunks": int, "status": "ok" | "error"}
    """
    try:
        sc_id = f"sc_{str(scholarship.id)[:8]}"
        title = scholarship.title or "Học bổng"
        
        # Xây dựng full-text mô tả học bổng
        parts = [f"# {title}"]
        parts.append(f"Đơn vị cấp: {scholarship.provider}")
        
        if scholarship.amount:
            parts.append(f"Giá trị: {scholarship.amount}")
        if scholarship.description:
            parts.append(scholarship.description)
        if scholarship.requirements:
            parts.append(f"Yêu cầu:\n{scholarship.requirements}")
        if scholarship.deadline:
            parts.append(f"Hạn nộp hồ sơ: {scholarship.deadline.strftime('%d/%m/%Y')}")
        if scholarship.gpa_required and scholarship.gpa_required > 0:
            parts.append(f"GPA tối thiểu: {scholarship.gpa_required}")
        if scholarship.category:
            label = "Nội bộ HVNH" if scholarship.category == "internal" else "Bên ngoài trường"
            parts.append(f"Phân loại: {label}")
            
        full_text = "\n\n".join(parts)
        
        extra_metadata = {
            "scholarship_id": sc_id,
            "title": title,
            "provider": scholarship.provider or "",
            "amount": scholarship.amount or "",
            "category": scholarship.category or "internal",
            "gpa_required": str(scholarship.gpa_required or 0),
            "deadline": scholarship.deadline.strftime("%d/%m/%Y") if scholarship.deadline else "",
            "image_url": scholarship.banner_url or "",
            "doc_type": "scholarship",
        }
        
        chunks = ingest_text_to_collection(
            collection_name=COLLECTION_SCHOLARSHIPS,
            text=full_text,
            source=f"admin_scholarship_{sc_id}",
            extra_metadata=extra_metadata,
            chunk_size=800,
            chunk_overlap=80,
        )
        
        logger.info(f"[ChromaSync] Scholarship '{title}' → {chunks} chunks indexed")
        return {"scholarship_id": sc_id, "chunks": chunks, "status": "ok"}
        
    except Exception as e:
        logger.error(f"[ChromaSync] Scholarship sync error: {e}")
        return {"scholarship_id": "", "chunks": 0, "status": "error", "error": str(e)}


def delete_scholarship_from_chromadb(scholarship_id: str) -> dict:
    """
    Xóa tất cả chunks liên quan đến scholarship khỏi ChromaDB.
    """
    try:
        client = get_chroma_client()
        col = get_or_create_collection(client, COLLECTION_SCHOLARSHIPS)
        
        sc_id = f"sc_{scholarship_id[:8]}"
        existing = col.get(
            where={"scholarship_id": sc_id},
            include=["metadatas"],
        )
        
        if existing and existing.get("ids"):
            col.delete(ids=existing["ids"])
            count = len(existing["ids"])
            logger.info(f"[ChromaSync] Deleted {count} chunks for scholarship '{sc_id}'")
            return {"deleted": count, "status": "ok"}
        
        return {"deleted": 0, "status": "ok"}
        
    except Exception as e:
        logger.error(f"[ChromaSync] Delete scholarship error: {e}")
        return {"deleted": 0, "status": "error", "error": str(e)}
