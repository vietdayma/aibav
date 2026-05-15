# HVNH Multi-Agent System — Agent Task Guide

> **Cap nhat:** 2026-04-29 | **Phien ban:** Final Defense Build

---

## Kien truc he thong

```
FRONTEND (React + TypeScript)  client/alothanh/src/
  pages/App.tsx        — Chat UI chinh
  pages/AdminApp.tsx   — Admin portal
  admincomponents/     — CRUD panels

BACKEND (FastAPI + Python)  server/
  main.py              — Entry point
  agents/              — LangGraph ReAct agents
  routers/             — FastAPI routes
  services/            — Business logic
  core/                — Config, security, DB, MinIO

DATA LAYER
  ChromaDB (port 8005) — Vector RAG DB
  PostgreSQL (port 5436) — Metadata DB
  MinIO (port 9005)    — Object Storage

n8n (online): https://scraping.n8nbav.space
  — Tu dong crawl HVNH website
  — Gui data vao /api/v1/pipeline/...
```

---

## Trang thai cac Agent

| Agent             | File                             | Collection ChromaDB                      | Status       |
|-------------------|----------------------------------|------------------------------------------|--------------|
| Router Agent      | agents/bav_router_agent.py       | —                                        | OK |
| Regulation Agent  | agents/bav_regulation_agent.py   | BAV_Regulations, BAV_Knowledge_Base      | OK |
| Research Agent    | agents/bav_research_agent.py     | BAV_Research_Papers, BAV_Academic_Sources| OK |
| Job Agent         | agents/bav_job_agent.py          | BAV_Job_JD_Cache, BAV_User_CV_Cache      | OK |
| Event Agent       | agents/bav_event_agent.py        | BAV_Events                               | OK |
| Scholarship Agent | agents/bav_scholarship_agent.py  | BAV_Scholarships                         | OK |
| IT Study Agent    | agents/bav_it_study_agent.py     | BAV_IT_Knowledge_Base                    | OK |
| Plagiarism Agent  | agents/bav_plagiarism_agent.py   | BAV_Academic_Sources                     | OK |

---

## Collections ChromaDB (BAV_PascalCase)

```
BAV_Knowledge_Base      — Quy che crawl tu hvnh.edu.vn
BAV_Regulations         — Quy che da index thu cong
BAV_Academic_Sources    — Nguon hoc thuat / dao van
BAV_IT_Knowledge_Base   — Tai lieu IT
BAV_Events              — Su kien 2026
BAV_Scholarships        — Hoc bong
BAV_Research_Papers     — Papers nghien cuu
BAV_Job_JD_Cache        — JD viec lam
BAV_User_CV_Cache       — CV sinh vien
```

> QUAN TRONG: Khong duoc doi ten collection. Phai khop voi server/core/config.py

---

## API Security

- Header bat buoc: X-API-Key: BAV_Secret_2026_###
- Dung trong: /api/v1/pipeline/*, /api/v1/admin/*, webhook n8n
- Khong can API Key: /api/v1/agents/* (auth bang JWT)
- Auth user: Authorization: Bearer <token>

---

## Cac tac vu can hoan thien truoc bao ve

### P0 — Bat buoc (Critical)

**1. Xac nhan du lieu ChromaDB day du**
```
GET /api/v1/pipeline/collections
GET /api/v1/pipeline/peek/BAV_Regulations?limit=3
GET /api/v1/pipeline/peek/BAV_Events?limit=3
GET /api/v1/pipeline/search/BAV_Regulations?q=quy che tot nghiep
```
Collection nao rong -> phai ingest:
- python -m server.services.event_ingest   (Events)
- python -m server.services.scholarship_ingest  (Scholarships)
- Trigger n8n crawl (Regulations)

**2. Test end-to-end tung agent**
```
Regulation: "Dieu kien tot nghiep la gi?"
Event:      "Su kien nao sap dien ra?"
Scholarship:"GPA 3.2, DRL 85 — toi co hoc bong khong?"
Job:        Upload CV -> phan tich -> tim JD phu hop
Research:   "Tim paper ve AI trong ngan hang"
Plagiarism: Upload 2 file -> kiem tra dao van
```

**3. Kiem tra MinIO buckets**
```
MinIO Console: http://localhost:9006
python scripts/setup_minio.py

Buckets can ton tai:
  regulation-documents
  research-papers
  job-documents
  user-cv-cache
  hvnh-documents
```

### P1 — Quan trong cho demo

**4. Deep Crawl — nap them quy che tu HVNH**
```
POST /api/v1/regulations/admin/crawl-all
Headers: X-API-Key: BAV_Secret_2026_###
Body: {"listing_url": "https://hvnh.edu.vn/pdt/vn/qdhvnh", "max_articles": 30}
```
Sau crawl, data tu dong:
1. Luu file vat ly vao MinIO (regulation-documents/raw/)
2. Index vao ChromaDB (BAV_Knowledge_Base)
3. Ghi metadata vao PostgreSQL (bang documents)

**5. n8n workflow — xac nhan tro dung URL production**
```
n8n: https://scraping.n8nbav.space
- HTTP Request nodes -> URL = https://bavassistant.io.vn/api/v1/...
- Header X-API-Key = BAV_Secret_2026_###
- Webhook Trigger URL dang active
```

### P2 — Nang cao UX

**6. Admin Document Manager (da co API, can UI)**
```
Endpoint san co:
  GET    /api/v1/pipeline/collections    — Danh sach collections + chunk count
  GET    /api/v1/pipeline/peek/{name}    — Xem chunks
  GET    /api/v1/pipeline/search/{name}  — Semantic search
  DELETE /api/v1/pipeline/delete/{name}  — Xoa chunks

Neu can UI -> them tab trong AdminApp.tsx
File: client/alothanh/src/admincomponents/
Pattern: copy tu EventsManagement.tsx
```

---

## Code Conventions (BAT BUOC tuan thu)

### Backend
```python
# Dung settings tu config (khong hardcode)
from server.core.config import settings
collection = settings.COLLECTION_REGULATIONS  # OK
collection = "BAV_Regulations"               # SAI

# Logger dung cach
from server.core.logging_config import setup_logger
logger = setup_logger("ten.module")

# MinIO upload — dung singleton
from server.core.minio_client import minio_client
url = minio_client.upload_bytes(bucket, object_name, data, content_type)

# API key auth cho admin endpoints
from server.core.security import get_api_key
@router.post("/endpoint")
async def my_endpoint(api_key: str = Depends(get_api_key)):
    ...
```

### Agent (LangGraph)
```python
# Pattern chuan cho critic/reviewer node
async def critic_node(state: AgentState) -> dict:
    # Auto-approve neu da iteration >= 2 (tranh loop)
    if state.get("iteration", 0) >= 2:
        return {"is_valid": True}
    # Thong bao than thien (khong harsh)
    feedback = AIMessage(content="Dang tim them thong tin...")
    return {"is_valid": False, "messages": [feedback]}
```

### ChromaDB Metadata
```python
extra_metadata = {
    "doc_type": "quy_che",       # required
    "title":    "Ten tai lieu",  # required
    "source":   "https://...",   # required
    "filename": "file.pdf",      # optional
}
```

---

## Lenh chay thuong dung

```bash
# Khoi dong backend
uvicorn server.main:app --host 0.0.0.0 --port 8000 --reload

# Khoi dong tat ca services  
start_all.bat               # Windows
./start_all.sh              # Linux/Mac

# Ngrok local test
start_ngrok_test.bat
python -X utf8 scripts/get_ngrok_url.py

# Xem ChromaDB data
python scripts/view_chromadb.py

# Nap du lieu su kien
python -m server.services.event_ingest

# Crawl quy che thu cong
python scripts/master_crawl.py

# Reset passwords demo
python scripts/reset_demo_passwords.py
```

---

## File quan trong KHONG duoc xoa

| File/Dir | Ly do |
|----------|-------|
| server/services/embedding_engine.py | Core RAG engine |
| server/core/config.py | Chi them, khong xoa settings |
| docker-compose.yml | Cau hinh services |
| docs/ai-skills/*.md | Convention docs |
| storage/data/regulation/ | Du lieu crawl that |
| .env | Credentials chinh |

---

## Checklist Demo Bao ve

```
[ ] Docker services dang chay (ChromaDB, MinIO, PostgreSQL)
[ ] Backend FastAPI khoi dong khong loi
[ ] Frontend React chay tren :3000 hoac :5173
[ ] Dang nhap duoc voi tai khoan demo
[ ] Chat Regulation Agent -> tra loi co References
[ ] Chat Event Agent -> hien su kien 2026
[ ] Hoi hoc bong -> agent hoi GPA + DRL -> tinh duoc
[ ] Admin -> Collections -> chunk > 0 trong ChromaDB
[ ] Admin -> Health -> ChromaDB/MinIO/PostgreSQL "ok"
[ ] So do kien truc slide ready
```
