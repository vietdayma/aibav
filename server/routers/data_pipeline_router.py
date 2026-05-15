"""
Data Pipeline Router — API endpoints cho admin kiểm soát luồng dữ liệu.

Endpoints:
  POST /api/pipeline/preview    — Upload file → preview (chưa lưu)
  POST /api/pipeline/commit     — Commit pipeline đã preview vào ChromaDB
  GET  /api/pipeline/collections — Liệt kê ChromaDB collections + stats
  GET  /api/pipeline/pending     — Liệt kê pipelines đang chờ commit
  GET  /api/pipeline/peek/{name} — Xem sample chunks trong collection
  GET  /api/pipeline/search/{name} — Tìm kiếm semantic trong collection
  DELETE /api/pipeline/delete/{name} — Xóa chunks theo filter metadata
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Query, Depends
from typing import Optional, List
from server.core.security import get_api_key
from server.core.config import settings

from server.services.data_pipeline import (
    prepare_pipeline,
    execute_pipeline,
    quick_ingest,
    get_all_collection_stats,
    get_pending_pipelines,
    COLLECTION_REGISTRY,
)
from server.core.logging_config import setup_logger

logger = setup_logger("router.data_pipeline")
router = APIRouter()


@router.post("/preview")
async def pipeline_preview(
    file: UploadFile = File(None),
    raw_text: Optional[str] = Form(None),
    collection: str = Form(settings.COLLECTION_KNOWLEDGE),
    doc_type: str = Form("general"),
    source: Optional[str] = Form(None),
    chunk_size: int = Form(700),
    chunk_overlap: int = Form(80),
    api_key: str = Depends(get_api_key)
):
    """
    Preview pipeline result — chạy Extract → Clean → Chunk nhưng KHÔNG lưu vào ChromaDB.
    Admin review kết quả trước khi commit.
    """
    if collection not in COLLECTION_REGISTRY:
        raise HTTPException(400, f"Unknown collection: {collection}. Available: {list(COLLECTION_REGISTRY.keys())}")

    raw_bytes = None
    filename = ""

    if file:
        raw_bytes = await file.read()
        filename = file.filename or "uploaded_file"
        source = source or filename
    elif raw_text:
        source = source or "manual_input"
    else:
        raise HTTPException(400, "Cần cung cấp file hoặc raw_text")

    result = prepare_pipeline(
        collection_name=collection,
        source=source,
        doc_type=doc_type,
        raw_text=raw_text,
        raw_bytes=raw_bytes,
        filename=filename,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    if result.status == "error":
        raise HTTPException(422, {"message": "Pipeline failed", "stages": result.stages})

    return result.to_preview()


@router.post("/commit")
async def pipeline_commit(pipeline_id: str = Form(...), api_key: str = Depends(get_api_key)):
    """
    Commit pipeline đã preview vào ChromaDB.
    pipeline_id là ID trả về từ /preview.
    """
    result = execute_pipeline(pipeline_id)

    if result.get("status") == "error":
        raise HTTPException(400, result)

    return result


@router.post("/quick-ingest")
async def pipeline_quick_ingest(
    file: UploadFile = File(None),
    raw_text: Optional[str] = Form(None),
    collection: str = Form(settings.COLLECTION_KNOWLEDGE),
    doc_type: str = Form("general"),
    source: Optional[str] = Form(None),
    chunk_size: int = Form(700),
    chunk_overlap: int = Form(80),
    api_key: str = Depends(get_api_key)
):
    """
    Quick ingest — prepare + commit ngay (không cần review).
    Dùng cho automation / n8n webhook.
    """
    if collection not in COLLECTION_REGISTRY:
        raise HTTPException(400, f"Unknown collection: {collection}")

    raw_bytes = None
    filename = ""

    if file:
        raw_bytes = await file.read()
        filename = file.filename or "uploaded_file"
        source = source or filename
    elif raw_text:
        source = source or "manual_input"
    else:
        raise HTTPException(400, "Cần cung cấp file hoặc raw_text")

    result = quick_ingest(
        collection_name=collection,
        source=source,
        doc_type=doc_type,
        raw_text=raw_text,
        raw_bytes=raw_bytes,
        filename=filename,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    if result.get("status") == "error":
        raise HTTPException(422, result)

    return result


@router.get("/collections")
async def pipeline_collections():
    """Liệt kê tất cả ChromaDB collections và status."""
    return {
        "collections": get_all_collection_stats(),
        "available_doc_types": [
            "general", "quy_che", "thong_bao", "event",
            "scholarship", "job_description", "it_study", "research",
        ],
    }


@router.get("/pending")
async def pipeline_pending():
    """Liệt kê pipelines đang chờ commit."""
    return {"pending": get_pending_pipelines()}


@router.get("/peek/{collection_name}", summary="[Admin] Xem sample dữ liệu trong collection")
async def pipeline_peek(
    collection_name: str,
    limit: int = 5,
    offset: int = 0,
):
    """
    Xem trực tiếp nội dung chunks trong ChromaDB collection.
    Dùng để demo / kiểm tra dữ liệu đã index đúng chưa.

    - limit: Số chunks muốn xem (mặc định 5)
    - offset: Bỏ qua N chunks đầu (để phân trang)
    """
    if collection_name not in COLLECTION_REGISTRY:
        raise HTTPException(400, f"Collection '{collection_name}' không tồn tại. "
                                 f"Available: {list(COLLECTION_REGISTRY.keys())}")
    try:
        from server.services.embedding_engine import get_chroma_client
        client = get_chroma_client()
        col = client.get_collection(collection_name)
        total = col.count()

        if total == 0:
            return {
                "collection": collection_name,
                "total_chunks": 0,
                "message": "Collection rỗng — chưa có dữ liệu nào được index.",
                "chunks": []
            }

        # Lấy sample với offset
        result = col.get(
            limit=min(limit, total),
            offset=min(offset, max(0, total - 1)),
            include=["documents", "metadatas"],
        )

        chunks = []
        for i, (doc, meta) in enumerate(zip(
            result.get("documents", []),
            result.get("metadatas", [])
        )):
            chunks.append({
                "index": offset + i + 1,
                "content_preview": doc[:500] + ("..." if len(doc) > 500 else ""),
                "content_length": len(doc),
                "source": meta.get("source", ""),
                "doc_type": meta.get("doc_type", ""),
                "subject": meta.get("subject", ""),
                "filename": meta.get("filename", ""),
                "chunk_index": meta.get("chunk_index", ""),
            })

        info = COLLECTION_REGISTRY.get(collection_name, {})
        return {
            "collection": collection_name,
            "label": info.get("label", ""),
            "agent": info.get("agent", ""),
            "total_chunks": total,
            "showing": f"{offset + 1}–{offset + len(chunks)} / {total}",
            "chunks": chunks,
        }

    except Exception as e:
        logger.error(f"[Peek] Error: {e}")
        raise HTTPException(500, str(e))


@router.get("/search/{collection_name}", summary="[Admin] Tìm kiếm semantic trong collection")
async def pipeline_search(
    collection_name: str,
    q: str,
    n: int = 5,
):
    """
    Tìm kiếm semantic trong collection — demo RAG retrieval.
    Trả về top-N chunks liên quan nhất đến câu hỏi.

    Ví dụ: /search/it_knowledge_base?q=lập trình hướng đối tượng là gì
    """
    if collection_name not in COLLECTION_REGISTRY:
        raise HTTPException(400, f"Collection '{collection_name}' không tồn tại.")
    try:
        from server.services.embedding_engine import advanced_rag_search
        results = advanced_rag_search(
            collection_name=collection_name,
            query=q,
            n_results=n,
            candidate_pool=20,
        )

        return {
            "collection": collection_name,
            "query": q,
            "total_results": len(results),
            "results": [
                {
                    "rank": i + 1,
                    "rrf_score": r.get("rrf_score", 0),
                    "content_preview": r["document"][:600] + ("..." if len(r["document"]) > 600 else ""),
                    "source": r["metadata"].get("source", ""),
                    "subject": r["metadata"].get("subject", ""),
                    "filename": r["metadata"].get("filename", ""),
                    "doc_type": r["metadata"].get("doc_type", ""),
                }
                for i, r in enumerate(results)
            ]
        }
    except Exception as e:
        logger.error(f"[Search] Error: {e}")
        raise HTTPException(500, str(e))


@router.delete("/delete/{collection_name}", summary="[Admin] Xóa chunks theo filter metadata")
async def pipeline_delete(
    collection_name: str,
    subject: Optional[str] = Query(None, description="Xóa theo subject (vd: DaoVan)"),
    filename: Optional[str] = Query(None, description="Xóa theo tên file (vd: DoAnCNTT.pdf)"),
    source: Optional[str] = Query(None, description="Xóa theo source path"),
    dry_run: bool = Query(True, description="True = chỉ đếm, không xóa thật | False = xóa thật"),
    api_key: str = Depends(get_api_key)
):
    """
    Xóa chunks khỏi ChromaDB collection theo filter metadata.

    **Luôn chạy dry_run=true trước** để xem số chunks sẽ bị xóa.
    Sau đó gọi lại với dry_run=false để xóa thật.

    Ví dụ xóa nhầm DaoVan vào it_knowledge_base:
    - `/delete/it_knowledge_base?subject=DaoVan&dry_run=true`
    - `/delete/it_knowledge_base?subject=DaoVan&dry_run=false`
    """
    if collection_name not in COLLECTION_REGISTRY:
        raise HTTPException(400, f"Collection '{collection_name}' không tồn tại.")

    if not any([subject, filename, source]):
        raise HTTPException(400, "Phải cung cấp ít nhất 1 filter: subject / filename / source. "
                                 "Không cho phép xóa toàn bộ collection qua endpoint này.")
    try:
        from server.services.embedding_engine import get_chroma_client
        client = get_chroma_client()
        col = client.get_collection(collection_name)
        total_before = col.count()

        # Build where clause (ChromaDB dùng $and nếu nhiều điều kiện)
        conditions = []
        if subject:   conditions.append({"subject":  {"$eq": subject}})
        if filename:  conditions.append({"filename": {"$eq": filename}})
        if source:    conditions.append({"source":   {"$eq": source}})

        where = conditions[0] if len(conditions) == 1 else {"$and": conditions}

        # Lấy IDs cần xóa
        found = col.get(where=where, include=["metadatas"])
        ids_to_delete = found.get("ids", [])
        metas = found.get("metadatas", [])

        if not ids_to_delete:
            return {
                "status": "not_found",
                "message": f"Không tìm thấy chunk nào khớp filter trong '{collection_name}'.",
                "filter": {"subject": subject, "filename": filename, "source": source},
                "total_before": total_before,
                "to_delete": 0,
            }

        # Thống kê nguồn file sẽ bị xóa
        sources_preview = list(set(
            m.get("filename") or m.get("source", "").split("/")[-1]
            for m in metas if m
        ))

        if dry_run:
            return {
                "status": "dry_run",
                "message": f"⚠️ DRY RUN — Chưa xóa. Gọi lại với dry_run=false để xóa thật.",
                "filter": {"subject": subject, "filename": filename, "source": source},
                "collection": collection_name,
                "total_chunks_before": total_before,
                "chunks_to_delete": len(ids_to_delete),
                "files_affected": sources_preview,
            }

        # Xóa thật
        col.delete(ids=ids_to_delete)
        total_after = col.count()

        logger.info(f"[Delete] Đã xóa {len(ids_to_delete)} chunks từ '{collection_name}' "
                    f"(filter: subject={subject}, filename={filename})")

        return {
            "status": "deleted",
            "message": f"✅ Đã xóa {len(ids_to_delete)} chunks khỏi '{collection_name}'.",
            "collection": collection_name,
            "filter": {"subject": subject, "filename": filename, "source": source},
            "chunks_deleted": len(ids_to_delete),
            "files_affected": sources_preview,
            "total_before": total_before,
            "total_after": total_after,
        }

    except Exception as e:
        logger.error(f"[Delete] Error: {e}")
        raise HTTPException(500, str(e))
