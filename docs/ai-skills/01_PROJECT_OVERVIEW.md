# Skill 01 — Project Overview & Domain Knowledge

## 1. Bối cảnh Dự án

Đây là **Hệ thống Multi-Agent RAG hỗ trợ sinh viên Học viện Ngân hàng Việt Nam (HVNH / Banking Academy of Vietnam — BAV)**.

- **Tên hệ thống**: BAV Assistant / ALO THÀNH
- **Domain**: Giáo dục đại học — Học viện Ngân hàng (HVNH)
- **Mục tiêu**: Giải đáp tự động các câu hỏi của sinh viên về quy chế, học bổng, sự kiện, tuyển dụng, nghiên cứu khoa học

---

## 2. Tech Stack

### Backend
| Thành phần | Công nghệ | Phiên bản |
|-----------|----------|-----------|
| API Framework | FastAPI | ≥ 0.100 |
| AI Orchestration | LangGraph | ≥ 0.2 |
| LLM Provider | OpenAI (`gpt-4o-mini`, `gpt-4o`) | Latest |
| Vector DB | ChromaDB | HttpClient mode |
| Object Storage | MinIO | Docker |
| Relational DB | PostgreSQL | Docker |
| Auth | JWT (python-jose) | HS256 |
| Web Search | Tavily API | — |
| Automation | n8n (webhook) | Docker |

### Frontend
| Thành phần | Công nghệ |
|-----------|----------|
| Framework | React 18 + TypeScript |
| Build Tool | Vite |
| State Mgmt | React Context / useState |
| HTTP / SSE | Fetch API (EventSource) |
| Routing | React Router v6 |

### Infrastructure
| Thành phần | Công nghệ |
|-----------|----------|
| Container | Docker Compose |
| Reverse Proxy | Nginx |
| Domain | bavassistant.io.vn |
| Monitoring | Streamlit Dashboard |

---

## 3. Domain Knowledge — HVNH

AI agent **phải hiểu** các thuật ngữ sau khi làm việc với codebase:

### Các Phòng Ban Quan Trọng
| Tên viết tắt | Tên đầy đủ | Vai trò |
|---|---|---|
| Phòng ĐT | Phòng Đào Tạo | Quản lý học vụ, đăng ký môn, bảo lưu |
| Phòng CTSV | Phòng Công tác Sinh viên | Học bổng, kỷ luật, rèn luyện |
| NCKH | Nghiên Cứu Khoa Học | Đề tài, bài báo, hội thảo |
| HVNH | Học viện Ngân hàng | Tên trường viết tắt |
| BAV | Banking Academy of Vietnam | English abbreviation |

### Thuật ngữ Đặc thù
- **GPA hệ 4** — Điểm trung bình tích lũy thang 4.0
- **Điểm rèn luyện (ĐRL)** — Điểm đánh giá kết quả rèn luyện sinh viên theo học kỳ
- **Học bổng KK** — Học bổng Khuyến khích (dành cho sv có thành tích học tập tốt)
- **Bảo lưu** — Tạm dừng học tập, giữ nguyên kết quả đã học
- **Chuẩn đầu ra** — Tiêu chuẩn tốt nghiệp (ngoại ngữ B1/B2, tin học)
- **Chứng chỉ nghề** — Chứng nhận nghề nghiệp (kế toán, ngân hàng, v.v.)
- **Tín chỉ** — Credit hour, đơn vị học tập
- **MSV** — Mã sinh viên (Student ID)

### Các Ngành Học Chính
| Mã ngành | Tên ngành |
|---------|-----------|
| BANK01 | Ngân hàng |
| FIN02 | Tài chính |
| ACC03 | Kế toán |
| IT04 | Công nghệ thông tin |
| BSAD05 | Quản trị Kinh doanh |
| LAW06 | Luật Kinh tế |

---

## 4. Kiến trúc Agents

### Router Agent (`bav_router_agent.py`)
- **Nhiệm vụ**: Phân luồng query đến đúng agent
- **Model**: `gpt-4o-mini` + JSON mode
- **Target latency**: < 1 giây
- **Output**: `{agent, major_code, confidence, refined_query, reason}`
- **Routes**: `job | regulation | major | research | general`

### Regulation Agent (`bav_regulation_agent.py`)
- **Nhiệm vụ**: Quy chế, học bổng, sự kiện, thủ tục hành chính
- **Collection**: `BAV_Regulations`, `BAV_Events`, `BAV_Scholarships`
- **Pattern**: LangGraph StateGraph (orchestrator → tools → critic → extract_sources)
- **Critic pattern**: Có node kiểm định tính cập nhật/chính xác của RAG

### Job Agent (`bav_job_agent.py`)
- **Nhiệm vụ**: Tìm việc, đánh giá CV, gửi HR email
- **Collection**: `BAV_Job_JD_Cache`, `BAV_User_CV_Cache`
- **Tools**: Tìm JD, parse CV, so sánh CV-JD, gửi email n8n webhook

### Research Agent (`bav_research_agent.py`)
- **Nhiệm vụ**: Nghiên cứu khoa học, học thuật
- **Collection**: `BAV_Research_Papers`, `BAV_Academic_Sources`
- **Tools**: Tavily web search + ChromaDB semantic search

### IT Study Agent (`bav_it_study_agent.py`)
- **Nhiệm vụ**: Tư vấn môn học IT, lộ trình học tập
- **Collection**: `BAV_IT_Knowledge_Base`

### Scholarship Agent (`bav_scholarship_agent.py`)
- **Nhiệm vụ**: Tính toán và tư vấn học bổng
- **Collection**: `BAV_Scholarships`

---

## 5. Cấu trúc thư mục

```
Graduation_Thesis/
├── server/                     # Backend FastAPI
│   ├── main.py                 # App entry point + router mounting
│   ├── core/
│   │   ├── config.py           # Settings (Pydantic BaseSettings)
│   │   ├── security.py         # JWT + API Key guards
│   │   ├── database.py         # SQLAlchemy engine
│   │   ├── minio_client.py     # MinIO wrapper
│   │   └── logging_config.py  # Logger factory
│   ├── agents/
│   │   ├── bav_router_agent.py
│   │   ├── bav_regulation_agent.py
│   │   ├── bav_job_agent.py
│   │   ├── bav_research_agent.py
│   │   ├── bav_scholarship_agent.py
│   │   ├── bav_it_study_agent.py
│   │   ├── bav_plagiarism_agent.py
│   │   └── tools/              # @tool functions cho từng agent
│   ├── routers/
│   │   ├── bav_*_router.py     # REST endpoint + SSE streaming
│   │   ├── auth_router.py
│   │   ├── chat_history_router.py
│   │   ├── data_pipeline_router.py
│   │   └── admin/              # Admin CRUD endpoints (require_admin)
│   ├── services/
│   │   ├── embedding_engine.py # Core RAG engine (dùng chung toàn hệ thống)
│   │   ├── data_cleaner.py     # Text cleaning / noise removal
│   │   ├── data_pipeline.py    # n8n integration pipeline
│   │   ├── event_ingest.py     # Event ingestion service
│   │   ├── scholarship_ingest.py
│   │   ├── job_indexer.py
│   │   └── file_parser.py      # PDF / DOCX parser
│   ├── models/                 # SQLAlchemy ORM models
│   └── data/                   # Static data (major codes, suggested questions)
├── client/alothanh/            # React frontend
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── types/              # TypeScript interfaces
│       ├── hooks/
│       └── services/           # API client functions
└── docs/
    └── ai-skills/              # 📍 Bạn đang đọc file này
```
