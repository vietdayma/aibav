"""
Job Indexer Service — Xử lý scrape, clean markdown, index vào ChromaDB và PostgreSQL.

Phân vùng n8n Workflows:
  Zone 1 (Scrape JD):  POST /webhook/scrape-jd  → action=scrape_jd
  Zone 2 (Sync Data):  POST /webhook/sync-data   → action=crawl_hvnh | crawl_drive

Flow:
  1. raw_markdown ← n8n Firecrawl scrape
  2. clean_jd()     ← strip noise, extract sections (regex-based, zero tokens)
  3. index_jd()     ← ChromaDB (vector) + PostgreSQL (metadata + lifecycle)
"""
import re
import asyncio
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional
import httpx
import chromadb
from sqlalchemy.orm import Session

from server.core.database import SessionLocal
from server.core.config import settings
from server.models.jobs import Job
from server.core.logging_config import setup_logger

logger = setup_logger("service.job_indexer")

# ChromaDB collection name riêng cho job JD cache
JOB_COLLECTION = settings.COLLECTION_JOB_JD
JD_EXPIRES_DAYS = 30


# =====================================================
# ZONE: MARKDOWN CLEANER
# =====================================================
from server.services.data_cleaner import clean_text_to_markdown_regex

def clean_jd(raw_markdown: str) -> dict:
    """
    Sử dụng unified cleaning logic kết hợp với trích xuất trường thông tin đặc thù cho JD.
    """
    # 1. Sử dụng core cleaning logic (Regex-based)
    text = clean_text_to_markdown_regex(raw_markdown, doc_type="job_description")
    
    # 2. Trích xuất email và phone từ raw (vì core cleaner có thể đã lọc bớt context xung quanh)
    emails = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', raw_markdown)
    phones = re.findall(r'(?:\+84|0)[\d\s\.\-]{8,12}', raw_markdown)
    hr_email = emails[0] if emails else None
    hr_phone = phones[0] if phones else None

    # 3. Trích xuất lương
    salary_match = re.search(
        r'(?i)(lương|salary|thu nhập|mức lương).{0,20}([\d\.,]+ ?[–\-] ?[\d\.,]+ ?(?:triệu|million|USD|VND)?)',
        raw_markdown
    )
    salary = salary_match.group(0)[:100] if salary_match else None

    # 4. Trích xuất deadline
    deadline_match = re.search(
        r'(?i)'
        r'(?:hạn nộp|deadline|ngày hết hạn|hết hạn|apply by|closing date|hạn ứng tuyển)'
        r'[:\s]*'
        r'(\d{1,2}[\/-]\d{1,2}[\/-]\d{2,4}'
        r'|\d{4}[\/-]\d{1,2}[\/-]\d{1,2}'
        r'|\d{1,2}\s+(?:tháng|th)\.?\s+\d{1,2}\s+(?:năm|n)?\s*\d{2,4}'
        r'|\d{1,2}\s+[A-Za-z]+\.?\s+\d{4})',
        raw_markdown
    )
    deadline = deadline_match.group(1).strip() if deadline_match else None

    # JD Summary dùng cho embedding
    jd_summary = text[:4500] if len(text) > 4500 else text

    # Lấy tiêu đề
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    title = lines[0].lstrip('#').strip() if lines else "Unknown Position"

    logger.info(
        f"[clean_jd] Unified Clean OK | Title: {title[:40]} | deadline={'found' if deadline else 'not found'}"
    )

    return {
        "title":          title[:300],
        "company":        None,
        "salary":         salary,
        "hr_email":       hr_email,
        "hr_phone":       hr_phone,
        "deadline":       deadline,
        "jd_summary":     jd_summary,
        "raw_markdown":   raw_markdown,
        "full_clean_text": text,
    }


# =====================================================
# ZONE: INDEX JD → ChromaDB + PostgreSQL
# =====================================================
def index_jd_to_store(url: str, clean_data: dict, company: str = None, expires_days: int = JD_EXPIRES_DAYS) -> str:
    """
    Lưu JD đã clean vào ChromaDB (vector search) và PostgreSQL (lifecycle).
    Trả về job_id.
    """
    expires_at = datetime.now(timezone.utc) + timedelta(days=expires_days)
    doc_id = hashlib.sha256(url.encode()).hexdigest()[:32]

    # ── ChromaDB ──────────────────────────────────────────────
    try:
        client = chromadb.HttpClient(host=settings.CHROMA_DB_HOST, port=settings.CHROMA_DB_PORT)
        try:
            col = client.get_collection(JOB_COLLECTION)
        except Exception:
            col = client.create_collection(JOB_COLLECTION)

        col.upsert(
            ids=[doc_id],
            documents=[clean_data["jd_summary"]],
            metadatas=[{
                "url":      url,
                "title":    clean_data.get("title", "")[:200],
                "company":  company or "",
                "hr_email": clean_data.get("hr_email") or "",
                "hr_phone": clean_data.get("hr_phone") or "",
                "salary":   clean_data.get("salary") or "",
                "deadline": clean_data.get("deadline") or "",   # ← deadline thật
                "expires_at": expires_at.isoformat(),
            }]
        )
        logger.info(f"[index_jd] ChromaDB upsert OK: {doc_id}")
    except Exception as e:
        logger.error(f"[index_jd] ChromaDB error: {e}")

    # ── PostgreSQL ────────────────────────────────────────────
    try:
        db: Session = SessionLocal()
        existing = db.query(Job).filter(Job.url == url).first()
        if existing:
            existing.job_title  = clean_data.get("title")
            existing.company    = company
            existing.salary     = clean_data.get("salary")
            existing.hr_email   = clean_data.get("hr_email")
            existing.hr_phone   = clean_data.get("hr_phone")
            existing.deadline   = clean_data.get("deadline")   # ← lưu deadline thật
            existing.jd_summary = clean_data.get("jd_summary")
            existing.raw_markdown = clean_data.get("raw_markdown")
            existing.expires_at = expires_at
            existing.is_active  = True
        else:
            job = Job(
                url=url,
                job_title    = clean_data.get("title"),
                company      = company,
                salary       = clean_data.get("salary"),
                hr_email     = clean_data.get("hr_email"),
                hr_phone     = clean_data.get("hr_phone"),
                deadline     = clean_data.get("deadline"),      # ← lưu deadline thật
                jd_summary   = clean_data.get("jd_summary"),
                raw_markdown = clean_data.get("raw_markdown"),
                expires_at   = expires_at,
            )
            db.add(job)
        db.commit()
        logger.info(f"[index_jd] PostgreSQL upsert OK: {url[:60]}")
    except Exception as e:
        logger.error(f"[index_jd] PostgreSQL error: {e}")
        db.rollback()
    finally:
        db.close()

    return doc_id


# =====================================================
# ZONE: PARALLEL SCRAPE + INDEX NHIỀU URLs
# =====================================================
async def scrape_and_index_url(url: str, company: str = None, webhook_url: str = None) -> dict:
    """Scrape 1 URL + clean + index. Dừng gọn, phù hợp dùng với asyncio.gather."""
    if not webhook_url:
        webhook_url = settings.N8N_SCRAPE_WEBHOOK_URL

    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            response = await client.post(webhook_url, json={"action": "scrape_jd", "url": url})
            response.raise_for_status()
            raw = response.text
    except Exception as e:
        logger.warning(f"[scrape_and_index_url] Scrape failed for {url}: {e}")
        return {"url": url, "success": False, "error": str(e)}

    clean_data = clean_jd(raw)
    clean_data["company"] = company
    doc_id = index_jd_to_store(url, clean_data, company=company)

    return {
        "url": url,
        "success": True,
        "doc_id": doc_id,
        "title": clean_data.get("title"),
        "company": company,
        "hr_email": clean_data.get("hr_email"),
        "hr_phone": clean_data.get("hr_phone"),
        "salary": clean_data.get("salary"),
        "summary_length": len(clean_data.get("jd_summary", "")),
    }


async def scrape_and_index_many(url_company_pairs: list[tuple[str, str]]) -> list[dict]:
    """
    Parallel scrape + index nhiều URL cùng lúc — dùng asyncio.gather.
    url_company_pairs: list of (url, company_name) tuples.
    """
    logger.info(f"[scrape_and_index_many] Bắt đầu parallel scrape {len(url_company_pairs)} URLs")
    tasks = [scrape_and_index_url(url, company) for url, company in url_company_pairs]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    success = sum(1 for r in results if isinstance(r, dict) and r.get("success"))
    logger.info(f"[scrape_and_index_many] Hoàn tất: {success}/{len(url_company_pairs)} thành công")
    return [r for r in results if isinstance(r, dict)]


# =====================================================
# ZONE: BM25 + SEMANTIC RETRIEVAL
# =====================================================
def search_indexed_jds(query: str, n_results: int = 2) -> list[dict]:
    """
    Tìm JD phù hợp nhất từ ChromaDB bằng semantic search.
    Trả về list các JD summary (gọn, max 2000 chars mỗi cái).
    """
    try:
        client = chromadb.HttpClient(host=settings.CHROMA_DB_HOST, port=settings.CHROMA_DB_PORT)
        col = client.get_collection(JOB_COLLECTION)
        count = col.count()
        if count == 0:
            return []

        results = col.query(
            query_texts=[query],
            n_results=min(n_results, count),
            include=["documents", "metadatas", "distances"]
        )
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]

        return [
            {
                "title": m.get("title", ""),
                "company": m.get("company", ""),
                "url": m.get("url", ""),
                "hr_email": m.get("hr_email", ""),
                "hr_phone": m.get("hr_phone", ""),
                "salary": m.get("salary", ""),
                "jd_summary": doc,
            }
            for doc, m in zip(docs, metas)
        ]
    except Exception as e:
        logger.error(f"[search_indexed_jds] Error: {e}")
        return []


# =====================================================
# ZONE: JOB EXPIRY PURGE
# =====================================================
def purge_expired_jobs() -> dict:
    """
    Xóa các JD hết hạn (expires_at < now) khỏi PostgreSQL và ChromaDB.
    Gọi từ background task hoặc admin API.
    """
    now = datetime.now(timezone.utc)
    deleted_pg = 0
    deleted_chroma = 0

    try:
        db: Session = SessionLocal()
        expired = db.query(Job).filter(Job.expires_at < now, Job.is_active == True).all()

        if expired:
            # Xóa từ ChromaDB
            try:
                client = chromadb.HttpClient(host=settings.CHROMA_DB_HOST, port=settings.CHROMA_DB_PORT)
                col = client.get_collection(JOB_COLLECTION)
                ids_to_delete = [hashlib.sha256(j.url.encode()).hexdigest()[:32] for j in expired]
                col.delete(ids=ids_to_delete)
                deleted_chroma = len(ids_to_delete)
            except Exception as e:
                logger.warning(f"[purge] ChromaDB delete partial: {e}")

            # Mark inactive trong PostgreSQL (soft delete)
            for job in expired:
                job.is_active = False
            db.commit()
            deleted_pg = len(expired)

        logger.info(f"[purge] Xóa {deleted_pg} jobs hết hạn (Chroma: {deleted_chroma})")
        return {"deleted_pg": deleted_pg, "deleted_chroma": deleted_chroma}

    except Exception as e:
        logger.error(f"[purge] Error: {e}")
        db.rollback()
        return {"error": str(e)}
    finally:
        db.close()
