# Skill 04 — RAG Pipeline Standard

> **RAG = Retrieval-Augmented Generation**
> Toàn bộ logic embedding, chunking, search được centralize tại `server/services/embedding_engine.py`.
> **KHÔNG duplicate logic này ở bất kỳ file nào khác.**

---

## 1. Kiến trúc RAG Pipeline

```
[Input Text / URL / File]
         │
         ▼
  ┌─────────────────┐
  │   Data Cleaner  │  → data_cleaner.py (remove noise, normalize)
  └────────┬────────┘
           │
           ▼
  ┌─────────────────┐
  │  Text Chunker   │  → chunk_text() — 700 chars/chunk, 80 overlap
  └────────┬────────┘
           │
           ▼
  ┌─────────────────┐
  │  embed_and_upsert│ → ChromaDB HttpClient
  └────────┬────────┘
           │
           ▼
  ┌─────────────────┐
  │  ChromaDB Store │  → BAV_* collections
  └────────┬────────┘
           │ (Query time)
           ▼
  ┌─────────────────────────────────┐
  │    advanced_rag_search()        │
  │  BM25 + Semantic + RRF Fusion   │
  └─────────────────────────────────┘
```

---

## 2. Ingest Pipeline — API chuẩn

### Dùng `ingest_text_to_collection()` cho text thô
```python
from server.services.embedding_engine import ingest_text_to_collection

# ✅ ĐÚNG — 1 lời gọi để clean + chunk + embed + upsert
chunks_indexed = ingest_text_to_collection(
    collection_name=settings.COLLECTION_REGULATIONS,  # Luôn dùng settings.*
    text=raw_text,
    source="https://hvnh.edu.vn/quy-che-2026",
    extra_metadata={
        "title": "Quy chế đào tạo 2026",
        "doc_type": "regulation",          # regulation | event | scholarship | job | research
        "year": "2026",
        "category": "academic",
    },
    chunk_size=700,    # Default — chỉ thay đổi nếu cần thiết
    chunk_overlap=80,  # Default — giữ nguyên trong hầu hết trường hợp
)
logger.info(f"Indexed {chunks_indexed} chunks")
```

### Metadata Schema chuẩn
```python
# Tất cả metadata value phải là STRING (ChromaDB requirement)
metadata = {
    "source": "https://...",          # URL gốc hoặc file path — BẮT BUỘC
    "title": "Tên tài liệu",          # Tiêu đề hiển thị cho người dùng
    "doc_type": "regulation",          # regulation|event|scholarship|job|research|general
    "year": "2026",                    # Năm tài liệu
    "category": "academic",           # Phân loại phụ
    "major_code": "FIN02",             # Nếu tài liệu dành cho ngành cụ thể
    "chunk_index": "0",               # Auto-added bởi ingest_text_to_collection
    
    # Cho Events
    "event_date": "2026-05-15",
    "event_location": "Hội trường A",
    
    # Cho Jobs
    "company": "Vietcombank",
    "deadline": "2026-06-30",
    "salary": "15-20 triệu",
    
    # Cho Scholarships
    "min_gpa": "3.2",
    "min_drl": "75",
}
```

---

## 3. Search — Cách dùng đúng

### Advanced RAG (Hybrid BM25 + Semantic) — Luôn ưu tiên dùng cái này
```python
from server.services.embedding_engine import advanced_rag_search

# ✅ ĐÚNG — Dùng advanced_rag_search với đủ tham số
results = advanced_rag_search(
    collection_name=settings.COLLECTION_REGULATIONS,
    query="điều kiện xét học bổng khuyến khích",
    n_results=5,
    candidate_pool=20,   # Lấy 20 ứng viên → BM25 re-rank → trả 5 tốt nhất
    max_chars=3500,      # Giới hạn token context cho LLM
    where={"major_code": "FIN02"},  # Optional metadata filter
)

# Kết quả trả về: list[dict]
for r in results:
    doc = r["document"]          # Nội dung chunk
    meta = r["metadata"]         # Dict metadata
    dist = r["distance"]         # Cosine distance (nhỏ hơn = tốt hơn)
    rrf = r["rrf_score"]         # RRF combined score (lớn hơn = tốt hơn)
```

### Semantic Search (chỉ dùng khi cần đơn giản)
```python
from server.services.embedding_engine import semantic_search

# Dùng khi không cần BM25 re-ranking (query đơn giản, collection nhỏ)
results = semantic_search(
    collection_name=settings.COLLECTION_EVENTS,
    query="sự kiện tháng 5",
    n_results=3,
    max_chars=2000,
)
```

### Format Context cho LLM
```python
from server.services.embedding_engine import format_rag_context

# Convert kết quả search → context string cho LLM
context = format_rag_context(results, max_chars=3500)
# Output: "[1] 📄 Nguồn: https://...\n{nội dung}\n\n[2] ..."
```

---

## 4. ChromaDB Client — Cách tạo đúng

```python
from server.services.embedding_engine import get_chroma_client, get_or_create_collection

# ✅ ĐÚNG — Dùng factory functions từ embedding_engine
client = get_chroma_client()
col = get_or_create_collection(client, settings.COLLECTION_REGULATIONS)
count = col.count()

# ❌ SAI — Tạo client trực tiếp (không dùng settings, không handle lỗi)
import chromadb
client = chromadb.HttpClient(host="localhost", port=8001)  # Hardcode!
col = client.get_collection("regulations")  # Sẽ lỗi nếu không tồn tại
```

---

## 5. Chunk Size Guide

| Loại tài liệu | chunk_size | chunk_overlap | Lý do |
|---|---|---|---|
| Quy chế (điều khoản dài) | 700 | 80 | Default — cân bằng ngữ nghĩa |
| Sự kiện (thông báo ngắn) | 400 | 50 | Thông tin cô đọng |
| JD (job description) | 500 | 60 | Mỗi phần JD là 1 ý |
| Research papers | 800 | 100 | Cần ngữ cảnh rộng hơn |
| CV (hồ sơ cá nhân) | 300 | 30 | Thông tin ngắn, facts |

---

## 6. Query Expansion — Tận dụng feature có sẵn

`advanced_rag_search()` đã tích hợp sẵn Query Expansion cho các từ khóa HVNH:

```python
# Các từ khóa được tự động expand trong embedding_engine.py:
"học bổng"   → "học bổng, hỗ trợ tài chính, trợ cấp, suất học bổng"
"việc làm"   → "việc làm, tuyển dụng, thực tập, job, career, công việc"
"đăng ký môn" → "đăng ký môn học, tín chỉ, thời khóa biểu"
"đạo văn"   → "đạo văn, sao chép, trùng lặp tài liệu, plagiarism"
"nghiên cứu" → "nghiên cứu khoa học, nckh, bài báo khoa học, paper, đề tài"
"thực tập"   → "thực tập, internship, kiến tập, tuyển dụng"

# → AI agent KHÔNG cần expand query thủ công — đã được xử lý tự động
```

---

## 7. Ingest Service Pattern

Mỗi domain có service riêng trong `server/services/`:

```
event_ingest.py         → Ingest events từ HVNH website
scholarship_ingest.py   → Ingest scholarship data
job_indexer.py          → Index JD từ n8n webhook
deep_crawl_regulation.py → Crawl và index quy chế HVNH
```

### Template Service mới
```python
# server/services/{domain}_ingest.py
from server.services.embedding_engine import ingest_text_to_collection
from server.services.data_cleaner import clean_text_to_markdown_regex
from server.core.config import settings
from server.core.logging_config import setup_logger

logger = setup_logger("service.{domain}_ingest")

async def ingest_{domain}_from_url(url: str) -> dict:
    """
    Ingest {domain} content từ URL.
    Returns: {"status": "success", "chunks": int, "source": str}
    """
    try:
        # 1. Fetch content
        # 2. Clean
        # 3. Ingest
        chunks = ingest_text_to_collection(
            collection_name=settings.COLLECTION_{DOMAIN},
            text=cleaned_text,
            source=url,
            extra_metadata={"doc_type": "{domain}", ...},
        )
        return {"status": "success", "chunks": chunks, "source": url}
    except Exception as e:
        logger.error(f"[{domain}_ingest] Failed: {e}")
        return {"status": "error", "error": str(e), "source": url}
```

---

## 8. Xử lý Collection Rỗng

```python
# ✅ ĐÚNG — Luôn kiểm tra trước khi query
results = advanced_rag_search(...)
if not results:
    return (
        "⚠️ Chưa có dữ liệu trong hệ thống. "
        "Vui lòng liên hệ Admin để nạp dữ liệu."
    )
```
