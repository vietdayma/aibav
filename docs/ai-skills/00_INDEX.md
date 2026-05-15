# 📚 BAV Multi-Agent System — AI Coding Agent Skill Set

> **Mục đích**: Bộ tài liệu chuẩn hóa dành cho AI coding agent (Cursor, GitHub Copilot, Claude, v.v.)
> khi làm việc trong dự án **Hệ thống Multi-Agent hỗ trợ sinh viên Học viện Ngân hàng (HVNH/BAV)**.
>
> Tuân theo các skill files này để đảm bảo code nhất quán, an toàn và dễ bảo trì.

---

## 📁 Danh sách Skill Files

| File | Nội dung | Bắt buộc |
|------|----------|-----------|
| [01_PROJECT_OVERVIEW.md](./01_PROJECT_OVERVIEW.md) | Kiến trúc tổng quan, tech stack, domain knowledge | ✅ |
| [02_NAMING_CONVENTION.md](./02_NAMING_CONVENTION.md) | Quy tắc đặt tên (file, biến, class, collection, endpoint) | ✅ |
| [03_AGENT_DEVELOPMENT.md](./03_AGENT_DEVELOPMENT.md) | Pattern tạo Agent mới (LangGraph StateGraph + Tools) | ✅ |
| [04_RAG_PIPELINE.md](./04_RAG_PIPELINE.md) | Pipeline RAG chuẩn: Ingest → Chunk → Embed → Search | ✅ |
| [05_API_ROUTER_CONVENTION.md](./05_API_ROUTER_CONVENTION.md) | FastAPI router pattern, security guards, SSE streaming | ✅ |
| [06_SECURITY_GUIDE.md](./06_SECURITY_GUIDE.md) | Auth (JWT + API Key), middleware, không hardcode secrets | ✅ |
| [07_CHROMADB_CONVENTION.md](./07_CHROMADB_CONVENTION.md) | Collection naming, upsert pattern, tránh lỗi phổ biến | ✅ |
| [08_ERROR_HANDLING.md](./08_ERROR_HANDLING.md) | Logging chuẩn, exception handling, fallback pattern | ✅ |
| [09_FRONTEND_CONVENTION.md](./09_FRONTEND_CONVENTION.md) | React/TypeScript patterns, SSE client, type definitions | ✅ |
| [10_SYSTEM_PROMPT_GUIDE.md](./10_SYSTEM_PROMPT_GUIDE.md) | Viết System Prompt chuẩn cho từng agent HVNH | ✅ |

---

## ⚡ Quick Reference — Quy tắc tuyệt đối KHÔNG vi phạm

```
❌ KHÔNG hardcode API Key / Secret vào source code
❌ KHÔNG đặt tên ChromaDB collection tùy tiện (phải dùng settings.COLLECTION_*)
❌ KHÔNG tạo agent mới mà không có SYSTEM_PROMPT rõ ràng
❌ KHÔNG bỏ qua require_admin/get_api_key trên admin endpoints
❌ KHÔNG tạo ChromaDB client trực tiếp — dùng get_chroma_client() từ embedding_engine
❌ KHÔNG import settings.X trực tiếp nhiều lần — import settings một lần ở đầu file
❌ KHÔNG return 200 OK khi có lỗi thực sự — dùng HTTPException đúng status code
```

---

## 🏗️ Sơ đồ luồng xử lý tổng quan

```
User Query (React)
      │
      ▼
  [API Gateway / FastAPI]
      │
      ▼
 bav_router_agent.py  ←── phân luồng bằng gpt-4o-mini (JSON mode)
      │
      ├──► regulation   → bav_regulation_agent.py  → ChromaDB: BAV_Regulations
      ├──► job          → bav_job_agent.py          → ChromaDB: BAV_Job_JD_Cache
      ├──► research     → bav_research_agent.py     → ChromaDB: BAV_Research_Papers
      ├──► major        → bav_it_study_agent.py     → ChromaDB: BAV_IT_Knowledge_Base
      └──► general      → trả lời trực tiếp

  Tất cả agents đều dùng:
    embedding_engine.py → advanced_rag_search() [BM25 + Semantic + RRF]
```
