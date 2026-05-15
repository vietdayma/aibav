import os
import io
import hashlib
from datetime import datetime
from server.core.logging_config import setup_logger

logger = setup_logger("service.data_persistence")

STORAGE_ROOT = "storage/data"

import re
import unicodedata

STORAGE_ROOT = "storage/data"

# Bucket mapping theo loại agent
MINIO_BUCKET_MAP = {
    "regulation": "regulation-documents",
    "job": "job-documents",
    "event": "event-documents",
    "research": "research-papers",
    "scholarship": "scholarship-documents",
    "major": "general-documents",
}

def slugify(text: str) -> str:
    """Converts Vietnamese text to a filesystem-friendly slug."""
    # Convert to NFKD, remove non-spacing marks (accents)
    text = unicodedata.normalize('NFKD', text)
    text = "".join([c for c in text if not unicodedata.combining(c)])
    # Convert 'đ' specifically
    text = text.replace('đ', 'd').replace('Đ', 'D')
    # Lowercase and remove non-alphanumeric
    text = text.lower()
    text = re.sub(r'[^a-z0-9]+', '-', text)
    return text.strip('-')

def save_data(agent: str, raw_content: bytes, processed_md: str, source_url: str, title: str = None):
    """
    Saves raw and processed data into agent-specific folders + uploads to MinIO.
    - agent: 'regulation', 'job', 'event', 'research', 'scholarship', 'major'
    - title: Optional descriptive title to use as filename
    
    Returns: (raw_path, proc_path) — local paths (MinIO upload is async best-effort)
    """
    minio_raw_url = None
    minio_proc_url = None
    
    try:
        # Generate stable filename
        url_hash = hashlib.md5(source_url.encode()).hexdigest()[:6]
        
        if title:
            name_part = slugify(title)[:60]
        else:
            name_part = source_url.split("/")[-1].split("?")[0].replace("%20", "_")[:50]
        
        if not name_part or name_part == "home.html":
            name_part = "doc"

        # Unique but descriptive: name_hash
        base_name = f"{name_part}_{url_hash}"

        # Determine file extension
        ext = ".html"
        if ".pdf" in source_url.lower(): ext = ".pdf"
        elif ".docx" in source_url.lower(): ext = ".docx"

        # ── 1. Save Raw Data (local) ─────────────────────────────
        raw_dir = os.path.join(STORAGE_ROOT, agent, "raw")
        os.makedirs(raw_dir, exist_ok=True)
        
        raw_path = os.path.join(raw_dir, f"{base_name}{ext}")
        with open(raw_path, "wb") as f:
            f.write(raw_content)

        # ── 2. Save Processed Markdown (local) ──────────────────
        proc_dir = os.path.join(STORAGE_ROOT, agent, "processed")
        os.makedirs(proc_dir, exist_ok=True)
        proc_path = os.path.join(proc_dir, f"{base_name}.md")
        
        # Thêm header Nguồn tham khảo để so sánh trực quan
        header = f"---\ntitle: {title or 'Document'}\nsource: {source_url}\ndate: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n---\n\n"
        header += f"> 🔗 **Nguồn gốc**: [{source_url}]({source_url})\n\n"
        
        processed_content = header + processed_md
        with open(proc_path, "w", encoding="utf-8") as f:
            f.write(processed_content)

        # ── 3. Upload to MinIO (best-effort, không block nếu lỗi) ──
        try:
            from server.core.minio_client import minio_client
            
            bucket = MINIO_BUCKET_MAP.get(agent, "general-documents")
            
            # Upload raw file
            minio_raw_url = minio_client.upload_bytes(
                bucket_name=bucket,
                object_name=f"raw/{base_name}{ext}",
                data=raw_content,
                content_type="application/pdf" if ext == ".pdf" else "text/html; charset=utf-8"
            )
            
            # Upload processed markdown
            proc_bytes = processed_content.encode("utf-8")
            minio_proc_url = minio_client.upload_bytes(
                bucket_name=bucket,
                object_name=f"processed/{base_name}.md",
                data=proc_bytes,
                content_type="text/markdown; charset=utf-8"
            )
            
            logger.info(
                f"[Persistence] MinIO upload OK: "
                f"raw={minio_raw_url or 'FAIL'} | "
                f"proc={minio_proc_url or 'FAIL'}"
            )
        except Exception as minio_err:
            logger.warning(f"[Persistence] MinIO upload failed (local save OK): {minio_err}")

        logger.info(f"[Persistence] Saved data: {base_name} | MinIO: {bool(minio_raw_url)}")
        return raw_path, proc_path

    except Exception as e:
        logger.error(f"[Persistence] Failed to save data: {e}")
        return None, None

def list_files(agent: str, category: str = "processed"):
    """Lists files for the dashboard explorer"""
    target_dir = os.path.join(STORAGE_ROOT, agent, category)
    if not os.path.exists(target_dir):
        return []
    
    files = []
    for f in os.listdir(target_dir):
        path = os.path.join(target_dir, f)
        files.append({
            "name": f,
            "path": path,
            "size": os.path.getsize(path),
            "mtime": datetime.fromtimestamp(os.path.getmtime(path))
        })
    # Sort by newest
    return sorted(files, key=lambda x: x["mtime"], reverse=True)

