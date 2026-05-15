# Skill 07 — ChromaDB Convention

> ChromaDB là vector store trung tâm của toàn hệ thống RAG.
> Mọi thao tác với ChromaDB phải đi qua `embedding_engine.py` — KHÔNG bypass.

---

## 1. Collection Naming — BAV_PascalCase

```
Format: BAV_{TênPascalCase}
```

### Bảng Collections đầy đủ
```python
# settings.COLLECTION_KNOWLEDGE        = "BAV_Knowledge_Base"
# settings.COLLECTION_REGULATIONS      = "BAV_Regulations"
# settings.COLLECTION_ACADEMIC         = "BAV_Academic_Sources"
# settings.COLLECTION_IT_KNOWLEDGE     = "BAV_IT_Knowledge_Base"
# settings.COLLECTION_EVENTS           = "BAV_Events"
# settings.COLLECTION_SCHOLARSHIPS     = "BAV_Scholarships"
# settings.COLLECTION_RESEARCH         = "BAV_Research_Papers"
# settings.COLLECTION_JOB_JD           = "BAV_Job_JD_Cache"
# settings.COLLECTION_CV_CACHE         = "BAV_User_CV_Cache"
```

### Thêm collection mới
1. Thêm vào `server/core/config.py`:
```python
class Settings(BaseSettings):
    ...
    COLLECTION_{NEW_DOMAIN}: str = "BAV_{NewDomain}"
```

2. Thêm vào `.env` nếu muốn override:
```bash
COLLECTION_NEW_DOMAIN=BAV_NewDomain
```

3. Export trong `embedding_engine.py` (cuối file):
```python
COLLECTION_{NEW_DOMAIN} = settings.COLLECTION_{NEW_DOMAIN}
```

---

## 2. Get/Create Collection — Dùng `get_or_create_collection()`

```python
from server.services.embedding_engine import get_chroma_client, get_or_create_collection

# ✅ ĐÚNG — get_or_create_collection xử lý các edge case:
# - Collection chưa tồn tại → create
# - Collection đã tồn tại → get
# - KeyError: '_type' bug → handled
client = get_chroma_client()
col = get_or_create_collection(client, settings.COLLECTION_REGULATIONS)

# ❌ SAI — client.get_collection() sẽ raise nếu không tồn tại
col = client.get_collection("BAV_Regulations")  # Exception!

# ❌ SAI — client.create_collection() sẽ raise nếu đã tồn tại
col = client.create_collection("BAV_Regulations")  # Exception!
```

---

## 3. Document ID Strategy — SHA256 Hash

```python
import hashlib

# ✅ ĐÚNG — Deterministic ID để upsert idempotent
# Format: sha256(source + chunk_index + content_prefix)[:32]
doc_id = hashlib.sha256(
    f"{source_url}_c{chunk_index}_{chunk_text[:30]}".encode()
).hexdigest()[:32]

# Lợi ích: Chạy ingest nhiều lần → KHÔNG duplicate (upsert thay thế)
# ❌ SAI — Random ID → duplicate documents khi re-ingest
import uuid
doc_id = str(uuid.uuid4())  # Mỗi lần ingest = 1 record mới!
```

---

## 4. Metadata Requirements

```python
# ✅ ĐÚNG — Tất cả metadata value phải là primitive types
# ChromaDB chỉ chấp nhận: str, int, float, bool
metadata = {
    "source": "https://hvnh.edu.vn/...",   # str
    "doc_type": "regulation",               # str
    "year": "2026",                          # str (KHÔNG phải int!)
    "chunk_index": "3",                     # str (KHÔNG phải int!)
    "is_active": True,                      # bool OK
    "score": 0.95,                          # float OK
}

# ❌ SAI — None hoặc list sẽ gây lỗi
metadata = {
    "tags": ["học bổng", "2026"],  # list → ChromaDB Error!
    "year": None,                   # None → ChromaDB Error!
    "data": {"key": "val"},        # dict → ChromaDB Error!
}

# ✅ FIX — Convert None thành empty string
metadata = {k: str(v) if v is not None else "" for k, v in raw_metadata.items()}
# Loại bỏ list/dict:
metadata = {k: str(v) for k, v in raw_metadata.items() if not isinstance(v, (list, dict))}
```

---

## 5. Batch Upsert — Giới hạn 500/batch

```python
# ✅ ĐÚNG — embed_and_upsert() đã xử lý batching tự động
from server.services.embedding_engine import embed_and_upsert

# Không cần lo về batch size — đã được handle bên trong
total = embed_and_upsert(
    collection_name=settings.COLLECTION_REGULATIONS,
    documents=chunks,      # list[str] — có thể có 10000+ items
    metadatas=metas,       # list[dict]
    ids=ids,               # list[str] optional
)

# Nếu tự upsert trực tiếp (không khuyến khích), phải batch:
BATCH_SIZE = 500
for i in range(0, len(documents), BATCH_SIZE):
    col.upsert(
        ids=ids[i:i+BATCH_SIZE],
        documents=documents[i:i+BATCH_SIZE],
        metadatas=metadatas[i:i+BATCH_SIZE],
    )
```

---

## 6. Query Filtering (Where Clause)

```python
# ✅ ĐÚNG — Filter theo metadata
results = advanced_rag_search(
    collection_name=settings.COLLECTION_SCHOLARSHIPS,
    query="học bổng khuyến khích",
    where={"doc_type": "scholarship"},              # Filter đơn
)

results = advanced_rag_search(
    collection_name=settings.COLLECTION_REGULATIONS,
    query="quy chế thi cử",
    where={"$and": [                                # Kết hợp nhiều điều kiện
        {"doc_type": {"$eq": "regulation"}},
        {"year": {"$gte": "2024"}},
    ]},
)

# ❌ SAI — Filter với key không tồn tại trong metadata
where={"nonexistent_key": "value"}  # Có thể trả về 0 kết quả mà không báo lỗi
```

---

## 7. Collection Health Check

```python
# Dùng để kiểm tra collection trước khi query
def check_collection_health(collection_name: str) -> dict:
    from server.services.embedding_engine import get_chroma_client
    
    try:
        client = get_chroma_client()
        col = client.get_collection(collection_name)
        count = col.count()
        return {
            "collection": collection_name,
            "status": "healthy" if count > 0 else "empty",
            "document_count": count,
        }
    except Exception as e:
        return {
            "collection": collection_name,
            "status": "error",
            "error": str(e),
        }
```

---

## 8. Xóa Documents Cũ (Purge)

```python
# ✅ ĐÚNG — Delete by IDs (khi biết ID cụ thể)
client = get_chroma_client()
col = client.get_collection(settings.COLLECTION_JOB_JD)
col.delete(ids=["id_1", "id_2", "id_3"])

# ✅ ĐÚNG — Delete by metadata filter
col.delete(where={"company": "Vietcombank", "is_expired": "true"})

# ✅ ĐÚNG — Xóa toàn bộ collection và tạo lại
client.delete_collection(settings.COLLECTION_JOB_JD)
# → get_or_create_collection() sẽ tự tạo lại khi cần

# ❌ SAI — Xóa bằng cách filter không chính xác
col.delete(where={"year": 2023})  # int → không match (phải là str "2023")
```

---

## 9. ChromaDB Connection Settings

```python
# Connection được config trong embedding_engine.py
# Ports mặc định:
# - ChromaDB HTTP: 8001 (hoặc CHROMA_DB_PORT từ .env)
# - ChromaDB Admin UI: 3001

# Kiểm tra kết nối:
from server.services.embedding_engine import get_chroma_client
client = get_chroma_client()
client.heartbeat()  # Trả về timestamp nếu OK

# Docker Compose service name:
# CHROMA_DB_HOST=chromadb (trong docker network)
# CHROMA_DB_HOST=localhost (local dev)
```

---

## 10. Lỗi Phổ Biến & Cách Sửa

| Lỗi | Nguyên nhân | Cách sửa |
|-----|-------------|----------|
| `KeyError: '_type'` | ChromaDB version mismatch | Dùng `get_or_create_collection()` |
| `ValueError: metadata value must be str/int/float/bool` | Có None hoặc list trong metadata | Convert: `{k: str(v) if v else "" for ...}` |
| `Collection not found` | Chưa tạo collection | Gọi `ingest_text_to_collection()` trước |
| `0 results` khi query | Collection rỗng hoặc filter sai | Check `col.count()`, kiểm tra `where` clause |
| Duplicate documents | Dùng random UUID làm ID | Dùng SHA256 hash của source+content |
| Slow query | candidate_pool quá lớn | Giảm `candidate_pool`, tăng `chunk_size` |
