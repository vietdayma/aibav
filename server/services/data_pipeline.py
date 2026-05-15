"""
Unified Data Pipeline Service — Kiểm soát luồng xử lý dữ liệu trước khi nạp Vector Store.

Pipeline 4 bước:
  Stage 1: EXTRACT   — file_parser.py (PDF/DOCX/Image + PaddleOCR fallback)
  Stage 2: CLEAN     — data_cleaner.py (Regex-based noise removal → Markdown)
  Stage 3: CHUNK     — embedding_engine.chunk_text() (Split thành chunks)
  Stage 4: COMMIT    — embedding_engine.embed_and_upsert() (Upsert vào ChromaDB)

Admin Flow:
  prepare_pipeline()  →  returns PipelineResult (preview, chưa lưu)
  execute_pipeline()  →  commit PipelineResult vào ChromaDB (bước cuối cùng)

Dùng bởi:
  - /api/pipeline/preview    — Preview trước khi commit
  - /api/pipeline/commit     — Xác nhận nạp vào vector store
  - /api/pipeline/collections — Xem trạng thái collections
"""
import hashlib
import uuid
from datetime import datetime
from dataclasses import dataclass, field, asdict
from typing import Optional

from server.services.file_parser import extract_text_from_bytes, detect_format
from server.services.data_cleaner import clean_text_to_markdown_regex
from server.core.config import settings
from server.services.embedding_engine import (
    chunk_text,
    embed_and_upsert,
    get_chroma_client,
    get_or_create_collection,
    COLLECTION_KNOWLEDGE,
    COLLECTION_REGULATIONS,
    COLLECTION_ACADEMIC,
    COLLECTION_IT_KNOWLEDGE,
    COLLECTION_EVENTS,
    COLLECTION_SCHOLARSHIPS,
    COLLECTION_RESEARCH,
    COLLECTION_JOB_JD,
    COLLECTION_CV_CACHE,
)
from server.core.logging_config import setup_logger

logger = setup_logger("service.data_pipeline")

# ── Collection registry: tên hiển thị + mô tả ────────────────────────────
COLLECTION_REGISTRY = {
    settings.COLLECTION_KNOWLEDGE:  {"label": "Quy chế & Văn bản hành chính", "agent": "regulation"},
    settings.COLLECTION_REGULATIONS: {"label": "Quy định & Chính sách", "agent": "regulation"},
    settings.COLLECTION_EVENTS:      {"label": "Sự kiện & Hội thảo", "agent": "event"},
    settings.COLLECTION_SCHOLARSHIPS: {"label": "Học bổng sinh viên", "agent": "scholarship"},
    settings.COLLECTION_JOB_JD:      {"label": "JD tuyển dụng", "agent": "job"},
    settings.COLLECTION_CV_CACHE:    {"label": "CV người dùng", "agent": "job"},
    settings.COLLECTION_IT_KNOWLEDGE: {"label": "Tài liệu học tập CNTT", "agent": "it_study"},
    settings.COLLECTION_ACADEMIC:     {"label": "Nguồn đối soát đạo văn", "agent": "plagiarism"},
    settings.COLLECTION_RESEARCH:     {"label": "Nghiên cứu khoa học", "agent": "research"},
}


# ══════════════════════════════════════════════════════════════════════════
# DATA CLASSES
# ══════════════════════════════════════════════════════════════════════════

@dataclass
class StageResult:
    """Kết quả mỗi stage trong pipeline."""
    stage: str
    status: str          # "ok" | "warning" | "error"
    message: str = ""
    data: dict = field(default_factory=dict)


@dataclass
class PipelineResult:
    """Toàn bộ kết quả pipeline — dùng để preview hoặc commit."""
    pipeline_id: str
    collection_name: str
    source: str
    doc_type: str
    created_at: str

    # Stage outputs
    raw_text: str = ""
    raw_char_count: int = 0
    raw_format: str = ""
    raw_pages: int = 0

    cleaned_text: str = ""
    cleaned_char_count: int = 0
    noise_removed_pct: float = 0.0

    chunks: list[str] = field(default_factory=list)
    chunk_count: int = 0
    chunk_size: int = 700
    chunk_overlap: int = 80

    metadata: dict = field(default_factory=dict)
    stages: list[dict] = field(default_factory=list)

    # Final status
    status: str = "pending"  # pending | ready | committed | error
    committed_count: int = 0

    def to_preview(self) -> dict:
        """Return preview data (cleaned text, chunks sample, stats) — NO raw text."""
        return {
            "pipeline_id": self.pipeline_id,
            "collection_name": self.collection_name,
            "source": self.source,
            "doc_type": self.doc_type,
            "status": self.status,
            "stages": self.stages,
            "stats": {
                "raw_char_count": self.raw_char_count,
                "raw_format": self.raw_format,
                "raw_pages": self.raw_pages,
                "cleaned_char_count": self.cleaned_char_count,
                "noise_removed_pct": self.noise_removed_pct,
                "chunk_count": self.chunk_count,
                "chunk_size": self.chunk_size,
            },
            "cleaned_text_preview": self.cleaned_text[:2000],
            "chunks_preview": [c[:300] for c in self.chunks[:5]],
            "metadata": self.metadata,
        }


# ── In-memory store for pending pipelines ─────────────────────────────────
_pending_pipelines: dict[str, PipelineResult] = {}


# ══════════════════════════════════════════════════════════════════════════
# CORE PIPELINE FUNCTIONS
# ══════════════════════════════════════════════════════════════════════════

def prepare_pipeline(
    collection_name: str,
    source: str,
    doc_type: str = "general",
    raw_text: str = None,
    raw_bytes: bytes = None,
    filename: str = "",
    content_type: str = "",
    extra_metadata: dict = None,
    chunk_size: int = 700,
    chunk_overlap: int = 80,
) -> PipelineResult:
    """
    Chạy pipeline từ Stage 1→3 (Extract → Clean → Chunk) — KHÔNG commit.
    Trả về PipelineResult để admin review trước khi gọi execute_pipeline().

    Args:
        collection_name: Tên ChromaDB collection đích
        source: Nguồn gốc dữ liệu (URL, filename, ...)
        doc_type: Loại doc (quy_che, job_description, event, scholarship, ...)
        raw_text: Text thô (nếu đã có sẵn text)
        raw_bytes: Bytes file (nếu cần extract)
        filename: Tên file gốc (để detect format)
        content_type: MIME type
        extra_metadata: Metadata bổ sung
        chunk_size: Kích thước chunk
        chunk_overlap: Overlap giữa chunks
    """
    pipeline_id = str(uuid.uuid4())[:12]
    result = PipelineResult(
        pipeline_id=pipeline_id,
        collection_name=collection_name,
        source=source,
        doc_type=doc_type,
        created_at=datetime.now().isoformat(),
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        metadata=extra_metadata or {},
    )

    logger.info(f"[Pipeline:{pipeline_id}] START | source={source[:60]} | collection={collection_name}")

    # ── Stage 1: EXTRACT ──────────────────────────────────────────────
    try:
        if raw_bytes and not raw_text:
            parsed = extract_text_from_bytes(raw_bytes, filename or "document", content_type)
            if not parsed["ok"]:
                result.stages.append(asdict(StageResult(
                    stage="extract", status="error",
                    message=f"Extract failed: {parsed.get('error', 'unknown')}",
                )))
                result.status = "error"
                return result

            raw_text = parsed["text"]
            result.raw_format = parsed["format"]
            result.raw_pages = parsed["pages"]
        elif raw_text:
            result.raw_format = "text"
            result.raw_pages = 1
        else:
            result.stages.append(asdict(StageResult(
                stage="extract", status="error",
                message="No input: raw_text hoặc raw_bytes phải được cung cấp",
            )))
            result.status = "error"
            return result

        result.raw_text = raw_text
        result.raw_char_count = len(raw_text)

        result.stages.append(asdict(StageResult(
            stage="extract", status="ok",
            message=f"Extracted {len(raw_text)} chars ({result.raw_format}, {result.raw_pages} pages)",
            data={"char_count": len(raw_text), "format": result.raw_format, "pages": result.raw_pages},
        )))

    except Exception as e:
        logger.error(f"[Pipeline:{pipeline_id}] Stage 1 EXTRACT error: {e}")
        result.stages.append(asdict(StageResult(stage="extract", status="error", message=str(e))))
        result.status = "error"
        return result

    # ── Stage 2: CLEAN ──────────────────────────────────────────────
    try:
        cleaned = clean_text_to_markdown_regex(raw_text, doc_type=doc_type)
        result.cleaned_text = cleaned
        result.cleaned_char_count = len(cleaned)
        result.noise_removed_pct = round(
            (1 - len(cleaned) / max(len(raw_text), 1)) * 100, 1
        )

        if len(cleaned) < 50:
            result.stages.append(asdict(StageResult(
                stage="clean", status="warning",
                message=f"Text quá ngắn sau clean ({len(cleaned)} chars)",
                data={"cleaned_chars": len(cleaned), "noise_pct": result.noise_removed_pct},
            )))
        else:
            result.stages.append(asdict(StageResult(
                stage="clean", status="ok",
                message=f"Cleaned: {len(raw_text)} → {len(cleaned)} chars ({result.noise_removed_pct}% noise removed)",
                data={"cleaned_chars": len(cleaned), "noise_pct": result.noise_removed_pct},
            )))

    except Exception as e:
        logger.error(f"[Pipeline:{pipeline_id}] Stage 2 CLEAN error: {e}")
        result.stages.append(asdict(StageResult(stage="clean", status="error", message=str(e))))
        result.status = "error"
        return result

    # ── Stage 3: CHUNK ──────────────────────────────────────────────
    try:
        chunks = chunk_text(cleaned, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        result.chunks = chunks
        result.chunk_count = len(chunks)

        result.stages.append(asdict(StageResult(
            stage="chunk", status="ok",
            message=f"Split into {len(chunks)} chunks (size={chunk_size}, overlap={chunk_overlap})",
            data={"chunk_count": len(chunks), "avg_chunk_len": sum(len(c) for c in chunks) // max(len(chunks), 1)},
        )))

    except Exception as e:
        logger.error(f"[Pipeline:{pipeline_id}] Stage 3 CHUNK error: {e}")
        result.stages.append(asdict(StageResult(stage="chunk", status="error", message=str(e))))
        result.status = "error"
        return result

    # ── Pipeline ready for review ─────────────────────────────────────
    result.status = "ready"
    _pending_pipelines[pipeline_id] = result

    logger.info(
        f"[Pipeline:{pipeline_id}] READY | "
        f"{result.raw_char_count} → {result.cleaned_char_count} chars | "
        f"{result.chunk_count} chunks | Waiting for commit..."
    )
    return result

def _log_to_db_and_minio(result: PipelineResult):
    try:
        from server.core.minio_client import minio_client
        from server.core.database import SessionLocal
        from server.models.documents import Document

        # Chuẩn hóa tên bucket (Bỏ tiền tố BAV_, chuyển thành chữ thường, thay _ bằng -)
        bucket_name = result.collection_name.lower().replace("bav_", "").replace("_", "-")[:63]
        minio_client.create_bucket_if_not_exists(bucket_name, make_public=True)

        # Determinte file format
        file_ext = "txt"
        if result.raw_format == "markdown": file_ext = "md"
        elif result.raw_format == "html": file_ext = "html"
        
        # Create safe filename from source
        safe_source = "".join([c if c.isalnum() else "_" for c in result.source])[:50]
        base_filename = f"{result.pipeline_id}_{safe_source}"

        # Upload exact textual content to MinIO (raw directory)
        minio_url = "unavailable"
        if result.raw_text:
            raw_bytes = result.raw_text.encode("utf-8")
            raw_path = f"raw/{base_filename}.{file_ext}"
            minio_url = minio_client.upload_bytes(bucket_name, raw_path, raw_bytes, content_type="text/plain; charset=utf-8")

        # Upload cleaned content to MinIO (processed directory)
        if hasattr(result, "cleaned_text") and result.cleaned_text:
            proc_bytes = result.cleaned_text.encode("utf-8")
            proc_path = f"processed/{base_filename}.md"
            minio_client.upload_bytes(bucket_name, proc_path, proc_bytes, content_type="text/markdown")

        # Save record to Postgres Document table
        with SessionLocal() as db:
            doc = Document(
                title=result.source,
                content=result.raw_text,
                doc_type=result.doc_type,
                source_url=result.source,
                minio_path=minio_url,
                raw_file_path=f"raw/{base_filename}.{file_ext}",
                chroma_collection=result.collection_name,
                chunk_count=result.chunk_count,
                processing_status="done"
            )
            db.add(doc)
            db.commit()
            
        logger.info(f"[DB Pipeline] Successfully saved {base_filename} to PG DB and MinIO (bucket: {bucket_name}, url: {minio_url})")
    except Exception as e:
        logger.error(f"[DB Pipeline] Error saving to Postgres DB/MinIO: {e}")



def execute_pipeline(pipeline_id: str) -> dict:
    """
    Stage 4: COMMIT — Nạp chunks vào ChromaDB.
    Chỉ gọi sau khi admin đã review qua prepare_pipeline().
    """
    result = _pending_pipelines.get(pipeline_id)
    if not result:
        return {"status": "error", "message": f"Pipeline '{pipeline_id}' not found or expired"}

    if result.status != "ready":
        return {"status": "error", "message": f"Pipeline status is '{result.status}', expected 'ready'"}

    try:
        source = result.source
        base_metadata = {"source": source, "doc_type": result.doc_type}
        if result.metadata:
            base_metadata.update({
                k: str(v) if v is not None else ""
                for k, v in result.metadata.items()
            })

        metadatas = [{**base_metadata, "chunk_index": str(i)} for i in range(len(result.chunks))]
        ids = [
            hashlib.sha256(f"{source}_c{i}_{result.chunks[i][:30]}".encode()).hexdigest()[:32]
            for i in range(len(result.chunks))
        ]

        committed = embed_and_upsert(result.collection_name, result.chunks, metadatas, ids=ids)
        result.committed_count = committed
        result.status = "committed"

        result.stages.append(asdict(StageResult(
            stage="commit", status="ok",
            message=f"Committed {committed} chunks to '{result.collection_name}'",
            data={"committed": committed, "collection": result.collection_name},
        )))

        # Clean up from pending store
        del _pending_pipelines[pipeline_id]

        logger.info(f"[Pipeline:{pipeline_id}] COMMITTED | {committed} chunks → {result.collection_name}")
        
        # Gọi bước lưu trữ file gốc sang PostgreSQL DB và MinIO để Admin có thể thao tác ở UI
        _log_to_db_and_minio(result)

        return {
            "status": "committed",
            "pipeline_id": pipeline_id,
            "collection": result.collection_name,
            "chunks_committed": committed,
        }

    except Exception as e:
        logger.error(f"[Pipeline:{pipeline_id}] Stage 4 COMMIT error: {e}")
        result.stages.append(asdict(StageResult(stage="commit", status="error", message=str(e))))
        result.status = "error"
        return {"status": "error", "message": str(e)}


# ══════════════════════════════════════════════════════════════════════════
# CONVENIENCE: Quick pipeline (prepare + execute in one call)
# ══════════════════════════════════════════════════════════════════════════

def quick_ingest(
    collection_name: str,
    source: str,
    doc_type: str = "general",
    raw_text: str = None,
    raw_bytes: bytes = None,
    filename: str = "",
    extra_metadata: dict = None,
    chunk_size: int = 700,
    chunk_overlap: int = 80,
) -> dict:
    """
    Pipeline nhanh: prepare + commit ngay (không cần review).
    Drop-in replacement cho embedding_engine.ingest_text_to_collection().
    """
    result = prepare_pipeline(
        collection_name=collection_name,
        source=source,
        doc_type=doc_type,
        raw_text=raw_text,
        raw_bytes=raw_bytes,
        filename=filename,
        extra_metadata=extra_metadata,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    if result.status == "error":
        return {"status": "error", "stages": result.stages}

    return execute_pipeline(result.pipeline_id)


# ══════════════════════════════════════════════════════════════════════════
# COLLECTION STATS
# ══════════════════════════════════════════════════════════════════════════

def get_all_collection_stats() -> list[dict]:
    """Lấy thống kê tất cả ChromaDB collections."""
    stats = []
    try:
        client = get_chroma_client()
        for cname, info in COLLECTION_REGISTRY.items():
            try:
                col = client.get_collection(cname)
                count = col.count()
                stats.append({
                    "name": cname,
                    "label": info["label"],
                    "agent": info["agent"],
                    "document_count": count,
                    "status": "active",
                })
            except Exception:
                stats.append({
                    "name": cname,
                    "label": info["label"],
                    "agent": info["agent"],
                    "document_count": 0,
                    "status": "not_created",
                })
    except Exception as e:
        logger.error(f"[Pipeline] Cannot connect to ChromaDB: {e}")
        stats.append({"error": str(e)})
    return stats


def get_pending_pipelines() -> list[dict]:
    """Liệt kê các pipeline đang chờ commit."""
    return [
        {
            "pipeline_id": pid,
            "collection": r.collection_name,
            "source": r.source,
            "doc_type": r.doc_type,
            "chunk_count": r.chunk_count,
            "status": r.status,
            "created_at": r.created_at,
        }
        for pid, r in _pending_pipelines.items()
    ]
