# 🎓 Hệ thống Multi-Agent AI - Học viện Ngân hàng (HVNH)

> Đồ án Tốt nghiệp 2026 — Hệ thống trợ lý AI đa tác nhân hỗ trợ sinh viên HVNH trong học tập, nghiên cứu khoa học, hỏi đáp quy chế và tư vấn ngành học.
> 
> **Production URL:** `https://bavassistant.io.vn`

📖 **[Xem tài liệu chi tiết → docs/system_overview.md](./docs/system_overview.md)**

---

## ⚡ Chạy Demo Nhanh

### Cách 1: Chạy tự động tất cả dịch vụ (Khuyên dùng 🚀)

Hệ thống có sẵn script tự động khởi chạy cùng lúc Backend, Frontend, Streamlit Dashboard và Ngrok:

- **Trên Windows**: Mở Terminal gõ `.\start_all.bat` (hoặc đúp chuột vào file `start_all.bat`).
- **Trên Mac / Linux / Git Bash / WSL**: Mở Terminal gõ `bash start_all.sh` (hoặc `./start_all.sh`).

*Lưu ý: Để tắt toàn bộ, bạn chỉ cần đóng các cửa sổ Terminal vừa mở (với Windows) hoặc nhấn `Ctrl+C` tại cửa sổ đang chạy (với Mac/Linux).*

### Cách 2: Chạy thủ công từng dịch vụ

```powershell
# 1. Backend FastAPI (port 8000)
$env:PYTHONPATH="D:\Graduation_Thesis"
$env:ENVIRONMENT="production"
python server\main.py

# 2. Frontend React (port 5173)
cd client\alothanh && npm start

# 3. Streamlit Dashboard (port 8501)
streamlit run dashboard/monitor.py

# 4. Kiểm tra server OK (Local)
curl http://localhost:8000/health

# 5. Kiểm tra server OK (Production)
curl https://bavassistant.io.vn/health
```

> ⚠️ Cần chạy ChromaDB + PostgreSQL trước. Xem `.env.example` để cấu hình.

---

## 🏗️ Kiến trúc Hệ thống Tổng quan (Multi-Agent Architecture)

Hệ thống được thiết kế theo mô hình kiến trúc phân lớp (Layered Architecture), kết hợp kỹ thuật **Advanced RAG** (Retrieval-Augmented Generation) và hệ sinh thái đa tác nhân **LangGraph**.

### 1. Sơ đồ Kiến trúc Phân lớp (Layered Architecture)

```mermaid
flowchart TD
    %% Định nghĩa các lớp
    subgraph UserLayer ["👤 Tầng Người Dùng"]
        FE["Giao diện\n(ReactJS + Vite)"]
    end

    subgraph FastAPILayer ["⚙️ Tầng API & Xử lý (FastAPI)"]
        ChatCtr["Chat Controller\n(SSE Streaming /chats/messages)"]
        Router["Sys_Router\n(Phân loại Agent)"]
        Parser["CV/File Parser & Prompt Builder"]
        Embedder["Embedding Engine\n(OpenAI)"]
    end

    subgraph AgentLayer ["🧠 Tầng Sinh Ngôn Ngữ & LLMs (LangGraph)"]
        JobAgent["💼 Job Multi-Agent\n(Tìm việc/Phân tích CV)"]
        RegAgent["📋 Regulation Agent\n(Tư vấn quy chế)"]
        ScholarAgent["🎓 Scholarship Agent\n(Học bổng)"]
        ResearchAgent["🔬 Research Agent\n(Nghiên cứu KH)"]
        PlagAgent["⚖️ Plagiarism Agent\n(Kiểm tra đạo văn)"]
        ITAgent["💻 IT Study Agent\n(Gia sư CNTT)"]
    end

    subgraph KnowledgeLayer ["📚 Tầng Tri thức Vector (RAG)"]
        Chroma[(ChromaDB\n9 BAV_PascalCase Collections)]
        BM25[(In-memory BM25\nRe-ranking)]
    end

    subgraph DataLayer ["🗄️ Tầng Dữ liệu & Lưu trữ (Backend)"]
        Postgres[(PostgreSQL DB\nLưu Session, User, Log)]
        MinIO[(MinIO Object Storage\nLưu File vật lý)]
        n8n["n8n Webhook\n(Gửi Email/Crawl Web)"]
    end

    %% Luồng chạy
    FE -- "POST /messages\n(JSON/FormData)" --> ChatCtr
    ChatCtr --> Router
    Router -- "Điều hướng" --> AgentLayer
    
    FE -- "Upload CV/Files" --> Parser
    Parser -- "Upload Bytes" --> MinIO
    
    AgentLayer -- "Truy vấn/Retrieve" --> Embedder
    Embedder -- "Vector Similarity" --> BM25
    BM25 -- "Top-K Chunks" --> Chroma
    
    AgentLayer -- "Persistence" --> Postgres
    JobAgent -- "Gửi Cover Letter" --> n8n
```

### 2. Biểu đồ Lớp chi tiết các Agent (Class Diagram)

Sơ đồ mô tả chi tiết chức năng Tool/Method mà mỗi con Agent sở hữu để phục vụ riêng cho Agent đó:

```mermaid
classDiagram
    class SystemRouter {
        +route_query(query: str) AgentType
        +validate_agent_status() bool
    }
    
    class BavJobAgent {
        <<Actor-Critic>>
        +SearchJobsTool(query)
        +ScrapeAndIndexJDTool(url)
        +SearchIndexedJDsTool(query)
        +SendCVToHRTool(email, cover_letter)
        -stream_evaluate_cv_vs_jd()
    }
    
    class BavRegulationAgent {
        <<RAG-based>>
        +SearchRegulationsTool(query)
        -stream_agent_response()
    }
    
    class PlagiarismAgent {
        <<Auditor>>
        +CheckPlagiarismTool(text)
        -compute_semantic_overlap()
        -sequence_matcher()
    }
    
    class ITStudyAgent {
        <<Mentor>>
        +SearchITKnowledgeTool(query)
        +CodeReviewTool(code)
    }
    
    class ScholarshipAgent {
        <<Action-Oriented>>
        +SearchScholarshipsTool(query)
        +RegisterScholarshipTool(form_data)
    }
    
    class ResearchAgent {
        <<Research Lab>>
        +SearchAcademicPaperTool(query)
        +SummarizePaperTool(paper_id)
        +PeerReviewTool(manuscript)
    }

    SystemRouter --> BavJobAgent : Routes to
    SystemRouter --> BavRegulationAgent
    SystemRouter --> PlagiarismAgent
    SystemRouter --> ITStudyAgent
    SystemRouter --> ScholarshipAgent
    SystemRouter --> ResearchAgent
```

### 3. Sơ đồ Hoạt động Chi tiết từng Multi-Agent (Workflow Flowcharts)

Để đảm bảo kết quả chính xác, mỗi Agent đều đóng vai trò như một hệ sinh thái thu nhỏ với nhiều Sub-Agents kiểm duyệt chéo lẫn nhau (Mô hình **Actor-Critic** trong LangGraph).

#### 3.1. 💼 Job Multi-Agent (Tư vấn Việc làm & Tuyển dụng)
```mermaid
flowchart TD
    User([Khách hàng / Sinh viên]) --> Input[Nhập JD hoặc Yêu cầu tìm việc]
    Input --> Planner["🧭 Orchestrator / Planner\n(Lập kế hoạch)"]
    
    Planner --> ToolSearch["🛠️ Tool: SearchJobs\n(Tìm 5-10 việc trên mạng)"]
    Planner --> ToolScrape["🛠️ Tool: Scrape & Index\n(Cào chi tiết JD qua n8n & Lưu ChromaDB)"]
    
    ToolSearch --> Critic["⚖️ Critic Auditor\n(Kiểm duyệt viên)"]
    ToolScrape --> Critic
    
    Critic -- "❌ Link lỗi / Web rác" --> Feedback["Gửi Feedback bắt tìm lại"]
    Feedback --> Planner
    
    Critic -- "✅ JD Hợp lệ" --> Matcher["🧠 CV Matcher\n(So khớp CV gốc của User với JD)"]
    Matcher --> SendEmail["📧 Tool: SendCVToHR\n(Kích hoạt n8n gửi Email tự động)"]
    
    SendEmail --> Output([Trả kết quả cho người dùng])
```

#### 3.2. ⚖️ Plagiarism Multi-Agent (Kiểm tra Liêm chính Học thuật)
```mermaid
flowchart TD
    User([Sinh viên]) --> Input[Upload Đồ án / Bài báo]
    Input --> Extract["Trích xuất Text\n(Loại bỏ nhiễu)"]
    
    Extract --> Semantic["🔍 Semantic Overlap Matcher\n(Tìm top tài liệu giống ý nghĩa trên ChromaDB)"]
    Extract --> Sequence["✍️ Exact String Alignment\n(Dò từng câu chữ giống hệt bằng SequenceMatcher)"]
    
    Semantic --> Synthesizer["📊 Báo cáo Đạo Văn (Aggregator)"]
    Sequence --> Synthesizer
    
    Synthesizer --> Report["Tạo JSON Cấu trúc\n(Bôi đỏ câu vi phạm)"]
    Report --> Output([Hiển thị Bảng Thống kê lên UI])
```

#### 3.3. 🔬 Research Multi-Agent (Nghiên cứu Khoa học)
```mermaid
flowchart TD
    User([Sinh viên]) --> Input[Tìm kiếm Paper hoặc Review Bài Viết]
    Input --> Planner["🧭 Research Orchestrator"]
    
    Planner --> ToolTavily["🛠️ Tool: Web Academic Search\n(Tìm trên Arxiv, Semantic Scholar)"]
    Planner --> ToolRAG["🛠️ Tool: ChromaDB RAG\n(Truy vấn DB nội bộ)"]
    
    ToolTavily --> Reviewer["⚖️ Peer Reviewer Auditor\n(Đánh giá logic và độ tin cậy của Nguồn)"]
    ToolRAG --> Reviewer
    
    Reviewer -- "❌ Nguồn kém uy tín" --> Refine["Tìm kiếm Nguồn khác"]
    Refine --> Planner
    
    Reviewer -- "✅ Nguồn chuẩn" --> Summary["✍️ Cấu trúc hóa Báo cáo (Tóm tắt Paper/Mock Review)"]
    Summary --> Output([Trả Báo cáo chi tiết])
```

#### 3.4. 📋 Regulation Multi-Agent (Quy chế & Thủ tục Hành chính)
```mermaid
flowchart TD
    User([Sinh viên Học viện]) --> Input[Hỏi Quy chế / Điểm số / Lịch thi / Tín chỉ]
    Input --> Planner["🧭 Regulation Orchestrator\n(Người điều phối)"]
    
    Planner --> ToolRAG["🛠️ Tool: ChromaDB RAG\n(Search Sổ tay SV, Khung chương trình)"]
    ToolRAG --> Critic["⚖️ Compliance Guard Auditor\n(Kiểm soát chuẩn mực)"]
    
    Critic -- "❌ Thiếu bối cảnh" --> Feedback["Gửi Feedback\n(Ví dụ: Hỏi lại SV thuộc Khóa/Ngành nào)"]
    Feedback --> Planner
    
    Critic -- "✅ Đủ điều kiện" --> Synthesizer["✍️ Rule Synthesizer"]
    Synthesizer --> Output([Trả lời rõ ràng kèm Trích dẫn Điều/Mục/Khoản luật])
```

#### 3.5. 💻 IT Study Multi-Agent (Gia sư Khoa CNTT)
```mermaid
flowchart TD
    User([Sinh viên CNTT]) --> Input[Hỏi bài tập / Sửa lỗi Bug / Tìm Slide/Lab]
    Input --> Planner["🧭 IT Mentor Orchestrator"]
    
    Planner --> ToolSearch["🛠️ Tool: Search IT Knowledge\n(Tra cứu Slide/Tài liệu nội bộ Khoa)"]
    Planner --> ToolCode["🛠️ Tool: Code Review / Debug\n(Phân tích Logic/Cú pháp code)"]
    
    ToolSearch --> Synthesizer["✍️ Pedagogical Synthesizer\n(Đóng vai Giảng viên Hướng dẫn)"]
    ToolCode --> Synthesizer
    
    Synthesizer --> Output([Giải thích theo phương pháp Socratic + Kèm Code Mẫu])
```

#### 3.6. 🎓 Scholarship & Event Agent (Nghiệp vụ Đăng ký & Học bổng)
```mermaid
flowchart TD
    User([Sinh viên]) --> Input[Tìm Học bổng / Xem Sự kiện Sắp diễn ra]
    Input --> Planner["🧭 Action-Oriented Orchestrator"]
    
    Planner --> ToolSearch["🛠️ Tool: Search Active Records\n(Quét các Sự kiện/Học bổng chưa hết hạn)"]
    ToolSearch --> Condition["🧠 Eligibility Matcher\n(Đánh giá GPA/Tiêu chí của SV)"]
    
    Condition --> ToolForm["🛠️ Tool: Call Form Link / Render Button\n(Kích hoạt Nút Đăng ký Mở Popup UI)"]
    ToolForm --> Output([Hiển thị Bảng tóm tắt + Render Nút 'Ứng tuyển ngay' bên ReactJS])
```

---

## 🤖 Bảng Tổng hợp Bộ Kỹ năng từng Agent

| Agent | Kiến trúc | Cơ sở Tri thức (DB) | Kỹ năng nổi bật (Tools) |
|-------|----------|----------------------|-----------------|
| 📋 **Regulation** | Compliance Guard | `hvnh_knowledge_base` | Truy vấn quy chế, sinh viên đối soát bối cảnh. |
| 🎓 **Scholarship** | Action-Oriented | `hvnh_scholarships` | Tìm lộ trình xét học bổng, Gọi Form đăng ký. |
| 🔬 **Research** | Research Lab | `nghien_cuu_khoa_hoc` | Tìm Paper, Peer Review/Mock Review bài báo. |
| 💼 **Job** | Actor-Critic | `job_jd_cache` | Cào JD tự động (n8n), Phân tích độ khớp CV, Gửi Email HR tự động. |
| 🎓 **IT Study** | Teacher-Guide | `it_knowledge_base` | Truy vấn File giáo trình/Lab, Phân tích Source code. |
| ⚖️ **Plagiarism** | Multi-step Auditor| `academic_sources` | Check Semantic Overlap, sinh bảng Report Bôi màu câu trùng lặp. |

---

## 📚 Quản lý Tri thức & Đối soát (New v5.0)

Hệ thống bổ sung 2 kho dữ liệu quan trọng phục vụ học tập và liêm chính học thuật:

### 1. IT Study Knowledge Base (`it_knowledge_base`)
- **Mục tiêu**: Lưu trữ toàn bộ giáo trình, bài giảng, đề thi CNTT của sinh viên.
- **Cơ chế**: Dữ liệu được cấu trúc hóa dưới dạng Markdown trước khi index để Agent Mentor có thể trích dẫn chính xác số trang/chương.

### 2. Academic Plagiarism Sources (`academic_sources`)
- **Mục tiêu**: Database chứa các đồ án, bài báo khoa học mẫu để đối soát.
- **Metrics Kiểm tra Đạo văn**:
    - **Semantic Overlap**: Sử dụng Vector Search để tìm các tài liệu có ý tưởng tương đồng.
    - **Exact String Alignment**: Sử dụng thuật toán `SequenceMatcher` để chỉ ra chính xác từng câu bị sao chép.
    - **Báo cáo 3 bảng**: Tổng quan (%), Danh sách nguồn, Chi tiết đoạn văn trùng lặp.

---

## 🔄 Data Pipeline — Kiểm soát luồng xử lý dữ liệu (NEW v6.0)

Toàn bộ dữ liệu từ mọi nguồn đều đi qua pipeline thống nhất tại `server/services/data_pipeline.py`:

```
                    ┌─────────────────────────────────────────────────────────┐
  Source            │  data_pipeline.py (Unified Pipeline)                   │
  ──────            │                                                        │
  PDF/DOCX/Image ──►│  Stage 1: EXTRACT (file_parser + PaddleOCR fallback)   │
  HTML crawl    ──►│  Stage 2: CLEAN   (data_cleaner regex → Markdown)      │
  n8n webhook   ──►│  Stage 3: CHUNK   (embedding_engine.chunk_text)        │
  Manual upload ──►│  Stage 4: ⏸️ PREVIEW / REVIEW ← Admin xem trước       │
                    │  Stage 5: COMMIT  (embed_and_upsert → ChromaDB)        │
                    └─────────────────────────────────────────────────────────┘
```

### API Endpoints Pipeline (Yêu cầu `X-API-Key` trong Header)

| Endpoint | Method | Mô tả |
|----------|--------|--------|
| `/api/v1/pipeline/preview` | POST | Upload file → preview (chưa lưu vào ChromaDB) |
| `/api/v1/pipeline/commit` | POST | Xác nhận commit pipeline → ChromaDB |
| `/api/v1/pipeline/quick-ingest` | POST | Pipeline nhanh (preview + commit 1 bước) |
| `/api/v1/pipeline/collections` | GET | Liệt kê tất cả ChromaDB collections + stats |
| `/api/v1/pipeline/pending` | GET | Các pipeline đang chờ commit |

---

## ⚙️ Embedding Engine (Advanced RAG v4.0)

Tất cả agents đều dùng chung engine tại `server/services/embedding_engine.py`:

```
Query
  ├─► Semantic search (ChromaDB) → top-20 candidates
  └─► BM25 re-rank (in-memory, ~2ms)
              │
              ▼
        RRF Fusion → top-5 final docs
              │
              ▼
        format_rag_context() → Final Output
```

**Overhead**: chỉ +3ms so với semantic thuần.

---

## 🔀 n8n Automation — Chi tiết 2 Workflow

> **n8n** tại `https://scraping.n8nbav.space` — bộ điều phối trung tâm tự động phát hiện, xử lý và đẩy dữ liệu mới vào hệ thống AI.

---

### Workflow 1 — "Luồng lấy dữ liệu từ BAV" (Schedule Trigger)

Tự động crawl dữ liệu từ 4 nguồn HVNH mỗi 12 giờ, merge kết quả, validate preview rồi thông báo Telegram.

```mermaid
flowchart LR
    ST(["⏰ Schedule Trigger\nmỗi 12h"])

    ST --> CQC["🌐 Crawl quy chế\nPOST /deep-crawl-regulations\ndoc_type=quy_che"]
    ST --> CTB["🌐 Crawl thông báo\nPOST /deep-crawl-regulations\ndoc_type=thong_bao"]
    ST --> CHB["🌐 Crawl học bổng\nPOST /deep-crawl-regulations\ndoc_type=scholarship"]
    ST --> CNCKH["🌐 Crawl NCKH\nPOST /deep-crawl-regulations\ndoc_type=research"]

    CQC --> MG["🔗 Merge\nappend"]
    CTB --> MG
    CHB --> MG
    CNCKH --> MG

    MG --> VP["🧠 validate and preview\nCode Node"]
    VP --> IF{"🔍 IF\ntotal_new > 0?"}
    IF -->|True| TG["📱 Send a text message\nTelegram Bot"]
    IF -->|False| END(["No-op"])
```

**Cấu hình từng node:**

| Node | URL / Config | Body |
|------|-------------|------|
| **Crawl quy chế** | `POST https://{ngrok}/api/v1/agents/regulation/admin/deep-crawl-regulations` | `{"listing_url": "https://hvnh.edu.vn/pdt/vn/qdhvnh", "doc_type": "quy_che", "max_articles": 30}` |
| **Crawl thông báo** | `POST https://{ngrok}/api/v1/agents/regulation/admin/deep-crawl-regulations` | `{"listing_url": "https://hvnh.edu.vn/pdt/vn/tbnv", "doc_type": "thong_bao", "max_articles": 20}` |
| **Crawl học bổng** | `POST https://{ngrok}/api/v1/agents/regulation/admin/deep-crawl-regulations` | `{"listing_url": "https://hvnh.edu.vn/ctsv/vn/hocbong", "doc_type": "scholarship", "max_articles": 15}` |
| **Crawl NCKH** | `POST https://{ngrok}/api/v1/agents/regulation/admin/deep-crawl-regulations` | `{"listing_url": "https://hvnh.edu.vn/vncn/vn/nckh", "doc_type": "research", "max_articles": 15}` |
| **Merge** | Mode: `Append` | Gộp output 4 nhánh thành 1 mảng |
| **validate and preview** | Code Node (JavaScript) | Đếm `total_new`, tạo summary text |
| **IF** | `{{ $json.total_new }} > 0` | |
| **Telegram** | `sendMessage` | Gửi danh sách tài liệu mới |

**validate and preview — Code Node:**
```javascript
const items = $input.all();
let total_new = 0;
let docs = [];
for (const item of items) {
  const data = item.json;
  if (data.total_new) total_new += data.total_new;
  if (data.new_docs) docs.push(...data.new_docs);
}
return [{
  json: {
    total_new,
    new_docs: docs,
    summary: docs.map((d, i) => `${i+1}. ${d.title}\n   🔗 ${d.url}`).join('\n\n'),
    checked_at: new Date().toISOString()
  }
}];
```

---

### Workflow 2 — "Luồng lấy dữ liệu và lưu vào ChromaDB và PostgreSQL" (Webhook)

Khi user hoặc agent gửi URL tuyển dụng → Firecrawl scrape → clean → index vào ChromaDB + PostgreSQL.

```mermaid
flowchart LR
    WH(["📩 Trigger nhận request\nWebhook POST"])
    SC["🕷️ Scrape data using\nfirecrawl\nPOST https://api.firecrawl.dev/..."]
    CD["🧠 Code in JavaScript\nClean + Extract fields\ntitle, salary, hr_email, deadline"]
    IN["⚡ FastAPI Index DB and\nChromaDB\nPOST /agents/job/ingest"]
    TG["📱 Thông báo khi có job\nTelegram sendMessage"]

    WH --> SC --> CD --> IN
    CD --> TG
```

**Cấu hình từng node:**

| Node | Config |
|------|--------|
| **Trigger** | Webhook URL: `https://scraping.n8nbav.space/webhook/scrape-jd` |
| **Firecrawl** | `POST https://api.firecrawl.dev/v1/scrape` + API Key, body: `{"url": "{{$json.url}}", "formats": ["markdown"]}` |
| **Code** | Extract title, salary, hr_email, hr_phone, deadline từ markdown |
| **FastAPI** | `POST https://{ngrok}/api/v1/agents/job/ingest` body chứa cleaned data |
| **Telegram** | Gửi thông báo tìm thấy JD mới |

**Code Node — Clean & Extract:**
```javascript
const md = $input.item.json.data?.markdown || '';

// Extract fields
const title = md.split('\n').find(l => l.trim().length > 5)?.replace(/^#+\s*/, '') || 'Unknown';
const emailMatch = md.match(/[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}/);
const phoneMatch = md.match(/(?:0|\+84)[3-9]\d{8}/);
const salaryMatch = md.match(/(?:lương|salary|thu nhập)[:\s]*([^\n]{5,60})/i);
const deadlineMatch = md.match(/(?:hạn nộp|deadline|hết hạn)[:\s]*([^\n]{5,40})/i);

return [{
  json: {
    jd_text: md.substring(0, 5000),
    title: title.substring(0, 200),
    hr_email: emailMatch?.[0] || null,
    hr_phone: phoneMatch?.[0] || null,
    salary: salaryMatch?.[1]?.trim() || null,
    deadline: deadlineMatch?.[1]?.trim() || null,
  }
}];
```

---

## 📊 Hệ thống Giám sát & Quản trị

### 1. React Admin Portal — `client/alothanh` (route `/admin`)
- User CRUD, Event & Scholarship CRUD, Application Oversight

### 2. Streamlit Analytics — `dashboard/monitor.py` (port 8501)
- Token & Cost Analytics, Agent Performance, RAG Analytics

---

## 🆕 Cập nhật Gần Nhất (Sẵn sàng Defense)

- **Fix lỗi ChromaDB**: Cố định (pin) phiên bản chromadb/chroma:0.5.23 trong docker-compose.yml để xử lý dứt điểm lỗi KeyError: '_type' khi schema thay đổi.
- **Fix UI Chat History**: Xử lý lỗi HTTP 500 trong chat_history_router.py do gán giá trị sai cho property gent_code (chỉ đọc), giúp lưu đầy đủ câu hỏi của người dùng và hiển thị đúng trên Sidebar.
- **Tối ưu UX Frontend**: 
  - Cải tiến giao diện Form tạo user (fix lỗi lost focus trên CreateUserModal.tsx).
  - Chỉnh sửa Nút Gợi ý (Chips) bám sát dữ liệu thật (VD: Tra cứu Đào tạo chuẩn, Học bổng Khuyến khích, Tạp chí NCKH, Code FastAPI/React).
  - Định dạng lại lời chào Welcome của các Agent thành Markdown danh sách gọn gàng, trực quan.

---

## 🚀 Hướng dẫn Triển khai lên VPS Production (Dành cho DevOps)

Dữ liệu cục bộ (Local) của hệ thống hiện tại **đã được nạp đầy đủ và chuẩn hóa 100%**. Để đưa lên VPS Production (`bavassistant.io.vn`) mà không bị mất dữ liệu, DevOps vui lòng thực hiện tuần tự các bước sau:

### Bước 1: Đóng gói toàn bộ dữ liệu từ Local
Toàn bộ dữ liệu của hệ thống (Vector DB, File vật lý, Relational DB) đều nằm trong thư mục `docker_data/` tại máy Local.
1. Tắt toàn bộ Docker ở máy Local:
   ```bash
   docker compose down
   ```
2. Nén toàn bộ thư mục `docker_data`:
   - Nén thư mục `docker_data/chroma` (Chứa Vector DB 0.5.20 ổn định).
   - Nén thư mục `docker_data/minio` (Chứa toàn bộ file PDF/DOCX đã bóc tách).
   - Nén thư mục `docker_data/postgres` (Chứa CSDL Session, User).
   *(Lưu ý: Có thể dùng WinRAR hoặc lệnh `tar -czvf docker_data.tar.gz docker_data/`)*

### Bước 2: Chuyển dữ liệu lên VPS Production
1. Upload file nén `docker_data.tar.gz` lên VPS Production (qua SCP, SFTP, MobaXterm...).
2. Tại VPS, giải nén đè vào thư mục gốc của project:
   ```bash
   tar -xzvf docker_data.tar.gz -C /path/to/Graduation_Thesis/
   ```
3. Đảm bảo cấp quyền cho thư mục MinIO và ChromaDB để Docker có quyền đọc ghi:
   ```bash
   sudo chmod -R 777 docker_data/
   ```

### Bước 3: Pull Code & Khởi chạy với Pinned Versions
ChromaDB đã được khóa version ở `0.5.20` để tránh lỗi `KeyError: '_type'`. Tuyệt đối không tự ý upgrade `chromadb` lên bản `0.5.23`.
```bash
git pull origin main
docker compose pull     # Tải chính xác các image version đã cấu hình (chroma:0.5.20)
docker compose up -d    # Khởi chạy ngầm toàn bộ dịch vụ (Postgres, MinIO, ChromaDB)
```

### Bước 4: Kiểm tra Sức khỏe Hệ thống
- **ChromaDB**: Kiểm tra dữ liệu vector có nhận diện đủ hay không bằng cách gọi API liệt kê Collections.
- **MinIO**: Đăng nhập `http://bavassistant.io.vn:9001` (user/pass: `minioadmin`/`minioadmin`) xem các bucket `academic-sources`, `it-knowledge-base` đã hiển thị đủ các file `.txt` và `.md` chưa.
- **API**: `curl https://bavassistant.io.vn/api/v1/health`

**⚠️ CẢNH BÁO QUAN TRỌNG:** KHÔNG được chạy script nạp lại dữ liệu (seed/ingest) trên VPS nếu thư mục `docker_data` đã được nén từ Local lên thành công, vì nó sẽ gây trùng lặp chunks trong ChromaDB.

---

## ✅ Hướng tiếp theo (Roadmap & Next Steps)

### 1. Chuẩn bị Kịch bản Demo cho Buổi Bảo vệ (Defense Day)
- **Tạo Account Sinh Viên Mẫu**: Thêm tài khoản sinh viên với thông tin ngành, khóa cụ thể để demo tính cá nhân hóa của Regulation Agent.
- **Tạo CV Mẫu**: Chuẩn bị sẵn 2 file CV (1 file Tốt, 1 file Kém) để test Job Agent, cho hội đồng thấy cách hệ thống chấm điểm và gửi Mail HR tự động qua n8n.

### 2. Tinh chỉnh LLM Prompts (System Prompts)
- Chạy thử nghiệm các câu hỏi "bẫy" (trap questions) và theo dõi qua Streamlit Dashboard để đảm bảo các Agent không bị Hallucination.
- Tinh chỉnh `agent_router.py` để xử lý các câu hỏi nằm ngoài phạm vi 6 Agent (ví dụ: các câu hỏi tán gẫu hoặc nằm ngoài ngữ cảnh HVNH).

### 3. Review Security & Token Usage
- Theo dõi log chi phí trên `Streamlit Analytics` để cân đối giới hạn token/ngày cho mỗi user, tránh việc bị DDoS làm cạn kiệt tài khoản OpenAI.
- Bật giới hạn Rate Limiting trên API Kong / Nginx.

### 4. Kiểm tra và Test các Luồng Dữ Liệu (Dành cho Tester & DevOps)

#### A. Test n8n Workflow 1 (Crawl Data định kỳ)
1. **Mở n8n** tại `https://scraping.n8nBAV.space`
2. **Cập nhật URL** trong 4 node crawl:
   ```
   URL = https://bavassistant.io.vn/api/v1/agents/regulation/admin/deep-crawl-regulations
   Header: X-API-Key = BAV_Secret_2026_###
   ```
3. **Chạy test bằng tay**: Click "Execute Workflow" → kiểm tra Telegram bot.

#### B. Test n8n Workflow 2 (Scrape JD)
1. **Cập nhật URL** node "FastAPI Index":
   ```
   URL = https://bavassistant.io.vn/api/v1/agents/job/ingest
   Header: X-API-Key = BAV_Secret_2026_###
   ```
2. **Gửi POST request thử**:
   ```bash
   curl -X POST https://scraping.n8nBAV.space/webhook/scrape-jd \
     -H "Content-Type: application/json" \
     -d '{"url": "https://www.topcv.vn/viec-lam/...", "company": "VCB"}'
   ```

#### C. Test Data Pipeline Endpoint (Preview/Commit)
Upload file PDF kiểm thử:
```bash
# Preview (chưa lưu)
curl -X POST http://localhost:8000/api/v1/pipeline/preview \
  -F "file=@path/to/document.pdf" \
  -F "collection=hvnh_knowledge_base" \
  -F "doc_type=quy_che"

# Nếu OK → commit:
curl -X POST http://localhost:8000/api/v1/pipeline/commit \
  -F "pipeline_id=abc123def456"
```

---

---

### Workflow 2 — 💼 Tự động Thu thập JD Tuyển Dụng

```mermaid
flowchart LR
    WH(["📩 Webhook\nNhận URL việc làm"])
    SC["🕷️ Scrape data\n(Firecrawl API)"]
    CD["🧠 Code Node\nClean + Extract\ntitle, salary, hr_email, deadline"]
    IN["⚡ FastAPI\nPOST /agents/job/ingest\nChromaDB + PostgreSQL"]

    WH --> SC --> CD --> IN
```

**Cơ chế Hybrid Scraping (Mới)**:
Để đảm bảo tính ổn định tối đa cho Agent Tuyển dụng:
1. **Primary**: Sử dụng n8n + Firecrawl (Scraping Cloud) để vượt qua các rào cản captcha/JS.
2. **Fallback**: Nếu n8n không phản hồi hoặc báo lỗi, server sẽ tự động dùng bộ thư viện `httpx` nội bộ để cào trực tiếp nội dung văn bản.

**Node — HTTP Ingest Body:**
```json
{
  "url":      "{{ $('Webhook').item.json.body.url }}",
  "jd_text":  "{{ $json.jd_text }}",
  "company":  "{{ $('Webhook').item.json.body.company }}",
  "title":    "{{ $json.title }}",
  "salary":   "{{ $json.salary }}",
  "hr_email": "{{ $json.hr_email }}",
  "hr_phone": "{{ $json.hr_phone }}",
  "deadline": "{{ $json.deadline }}"
}
```

---

### Setup Telegram Bot (3 bước)

```bash
# Bước 1: Chat với @BotFather trên Telegram
#   /newbot → đặt tên → nhận BOT_TOKEN

# Bước 2: Gửi 1 tin cho bot, sau đó lấy chat_id:
curl https://api.telegram.org/bot{TOKEN}/getUpdates
# → Tìm "chat":{"id": -100xxxxxx} → đó là CHAT_ID

# Bước 3: Thêm vào .env:
# TELEGRAM_BOT_TOKEN=123456:AAF...
# TELEGRAM_CHAT_ID=-100123456789
```

### Test thử ngay (dry_run)

```bash
curl -X POST http://localhost:8000/api/v1/agents/regulation/admin/deep-crawl-regulations \
  -H "Content-Type: application/json" \
  -d '{"dry_run": true, "max_articles": 5}'
# Trả về danh sách link sẽ crawl, không index thật
```

---

## 📚 Dữ liệu HVNH

- **17 ngành hệ chuẩn**: `server/data/hvnh_majors.py`
- **URLs crawl theo doc_type**: `server/data/hvnh_urls.py` ← tự cập nhật tại đây
- **ChromaDB collections**:
  - `hvnh_knowledge_base` — Quy chế, văn bản
  - `hvnh_majors` — Thông tin ngành học
  - `job_jd_cache` — JD tuyển dụng đã index


## 🔬 Research Agent — Tools Chi tiết

| Tool | Endpoint | Chức năng |
|------|----------|-----------| 
| `search_knowledge_base` | *(nội bộ)* | Tìm papers trong ChromaDB |
| `search_web` | *(nội bộ)* | Tìm kiếm web qua Tavily |
| `summarize_url_tool` | `POST /agents/research/tools/summarize` | Tóm tắt trang web/paper từ URL |
| `create_outline_tool` | `POST /agents/research/tools/outline` | Tạo đề cương NCKH |
| `compare_papers_tool` | `POST /agents/research/tools/compare` | So sánh 2 tài liệu |

---

## 💼 BAV Job Agent — Luồng Hoạt động

```mermaid
sequenceDiagram
    participant U as 👤 User
    participant FE as ReactJS (Frontend)
    participant BE as FastAPI (Server)
    participant FP as 📝 FileParser (Service)
    participant DC as 🧠 DataCleaner (AI Service)
    participant EE as ⚡ EmbeddingEngine (Service)
    participant LG as 🤖 Job Agent (LangGraph)

    U->>FE: Upload CV + Input Query
    FE->>BE: POST /agents/job/evaluate/stream
    
    rect rgb(240, 240, 240)
    Note over BE, EE: High-End CV Processing Pipeline (Sequential)
    BE->>FP: extract_text_from_bytes(file)
    FP-->>BE: Raw Text (PaddleOCR fallback for scans)
    BE->>DC: clean_text_to_markdown_with_llm(raw_text)
    DC-->>BE: Structured Markdown (AI Cleaned)
    BE->>EE: ingest_text_to_collection(user_cv_cache)
    EE-->>BE: Chunks indexed in ChromaDB
    end

    BE->>LG: Invoke agent(cv_markdown, query)
    Note over LG: Actor-Critic Loop (Search -> Scrape -> Critique)
    LG-->>BE: Stream tokens (SSE)
    BE-->>FE: SSE Stream
    FE-->>U: Hiển thị kết quả đánh giá chi tiết
```

---

## 🚀 Hướng dẫn Khởi chạy

### Yêu cầu hệ thống
- **Python** 3.10+
- **Docker Desktop** (bật trước khi chạy)
- **OpenAI API Key**, **Tavily API Key**, **Firecrawl API Key**
- **n8n** (self-hosted trên VPS hoặc localhost)

### 1. Clone & Cấu hình


Tạo file `.env`:

```env
# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5436/hvnh_agent_db

# ChromaDB
CHROMA_DB_HOST=localhost
CHROMA_DB_PORT=8005

# MinIO
MINIO_ENDPOINT=localhost:9005
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin

# OpenAI
OPENAI_API_KEY=sk-...

# Tavily (Web Search)
TAVILY_API_KEY=tvly-...

# n8n Webhook (unified)
N8N_SCRAPE_WEBHOOK_URL=https://your-n8n.domain/webhook/scrape-jd

# Telegram Bot Notification
TELEGRAM_BOT_TOKEN=your-bot-token
TELEGRAM_CHAT_ID=your-chat-id

# Security
SECRET_KEY=your-secret-key
```

### 2. Khởi động Docker Services

```bash
docker compose up -d
docker compose ps
```

### 3. Cài thư viện Python

```bash
python -m venv .venv
.\.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # Linux/Mac

pip install -r server/requirements.txt
```

### 4. Chạy Backend

```powershell
# Windows
$env:PYTHONPATH="d:\Graduation_Thesis"
d:\Graduation_Thesis\.venv\Scripts\python.exe server\main.py
```

```bash
# Linux/Mac
PYTHONPATH=. python server/main.py
```

### 5. Expose server ra ngoài (cho n8n)

```powershell
# Cài ngrok nếu chưa có: https://ngrok.com/download
ngrok http 8000
# Copy URL dạng: https://xxxx.ngrok-free.app
# Dùng URL này cho n8n nodes
```

### 6. Truy cập

| URL | Mô tả |
|-----|-------|
| `http://localhost:8000/api/v1/docs` | 📖 Swagger API Docs |
| `http://localhost:8000/research/playground` | 🎮 Research Agent Playground |
| `http://localhost:8000/health` | ❤️ Health Check |

---

## 📁 Cấu trúc Dự án

```
Graduation_Thesis/
├── server/
│   ├── agents/
│   │   ├── bav_regulation_agent.py     # Quy chế HVNH
│   │   ├── bav_research_agent.py       # Nghiên cứu khoa học
│   │   ├── bav_job_agent.py            # CV + job matching
│   │   ├── bav_event_agent.py          # Sự kiện & hội thảo
│   │   ├── bav_scholarship_agent.py    # Học bổng sinh viên
│   │   ├── bav_it_study_agent.py       # Hỗ trợ học tập CNTT
│   │   ├── bav_plagiarism_agent.py     # Kiểm tra đạo văn
│   │   └── bav_router_agent.py         # LLM Router điều phối
│   ├── routers/
│   │   ├── bav_regulation_router.py    # +deep-crawl + notify
│   │   ├── bav_job_router.py
│   │   ├── bav_event_router.py
│   │   ├── bav_scholarship_router.py
│   │   ├── data_pipeline_router.py     # ✨ NEW: Preview/Commit pipeline
│   │   ├── chat_history_router.py
│   │   └── auth_router.py
│   ├── services/
│   │   ├── data_pipeline.py            # ✨ NEW: Unified pipeline orchestration
│   │   ├── deep_crawl_regulation.py    # Crawl listing→article→PDF
│   │   ├── file_parser.py              # PDF/DOCX/Image + PaddleOCR
│   │   ├── data_cleaner.py             # Regex + LLM cleaning
│   │   ├── embedding_engine.py         # ChromaDB chunk + BM25 + RRF
│   │   ├── chromadb_sync.py            # Admin CRUD → ChromaDB sync
│   │   ├── event_ingest.py             # Seed data sự kiện
│   │   ├── scholarship_ingest.py       # Seed data học bổng
│   │   └── job_indexer.py              # JD scrape + index
│   ├── data/
│   │   ├── hvnh_urls.py
│   │   └── hvnh_majors.py
│   ├── core/
│   └── main.py
├── client/alothanh/
│   └── src/
│       ├── components/
│       │   ├── Sidebar.tsx              # ✨ Three-dot menu per agent
│       │   ├── ChatHistoryModal.tsx     # ✨ NEW: Chat history modal
│       │   ├── MainChat.tsx
│       │   └── ChatInput.tsx
│       ├── pages/App.tsx
│       └── apis/chatApi.tsx
├── storage/data/                        # Raw + processed files (hậu kiểm)
├── docker-compose.yml
├── start_all.bat                        # ✨ Auto clear cache + start all
├── .env
└── README.md
```

---

## 🛠️ Tech Stack

| Layer | Công nghệ |
|-------|-----------|
| **Backend** | FastAPI, Python 3.10, Uvicorn |
| **AI/Agent** | LangGraph, LangChain, OpenAI GPT-4o-mini |
| **Vector DB** | ChromaDB |
| **Database** | PostgreSQL |
| **Web Search** | Tavily API |
| **Web Scraping** | Firecrawl API |
| **CV Parsing** | pdfplumber, PyPDF2, python-docx |
| **Frontend** | ReactJS, TypeScript |
| **Automation** | n8n (self-hosted) |
| **Notification** | Telegram Bot API |
| **Containerization** | Docker Compose |

---

## 📊 API Endpoints

```
# ── Job Agent ───────────────────────────────────────────────────
POST  /api/v1/agents/job/evaluate/stream           Upload CV (form) + stream đánh giá vs JD
POST  /api/v1/agents/job/ingest                    [n8n] Nhận JD đã clean → index ChromaDB + PG

# ── Research Agent ──────────────────────────────────────────────
POST  /api/v1/agents/research/research/chat/stream Streaming hỏi đáp nghiên cứu (SSE)
POST  /api/v1/agents/research/tools/summarize      Tóm tắt trang web/paper theo URL
POST  /api/v1/agents/research/tools/outline        Tạo đề cương NCKH từ chủ đề
POST  /api/v1/agents/research/tools/compare        So sánh 2 papers/tài liệu

# ── Regulation Agent ────────────────────────────────────────────
POST  /api/v1/agents/regulation/chat/stream                    Streaming hỏi đáp quy chế (SSE)
POST  /api/v1/agents/regulation/admin/deep-crawl-regulations   [n8n] Deep crawl listing → PDF → index
POST  /api/v1/agents/regulation/admin/notify-new-docs          [n8n] Gửi Telegram khi có tài liệu mới
GET   /api/v1/agents/regulation/documents/info                 Thống kê knowledge base

# ── Major Advisor Agent ─────────────────────────────────────────
POST  /api/v1/agents/major/chat/stream             Streaming tư vấn ngành học (SSE)
GET   /api/v1/agents/major/majors                  Danh sách 17 ngành học HVNH
```

---

*Multi-Agent Global Ecosystem v6.0 — Học viện Ngân hàng 2026*

---

## 📋 Changelog — 09/04/2026 (Phiên làm việc hôm nay)

### ✅ Những gì đã thực hiện

#### 1. 🗄️ MinIO Integration — Lưu trữ file gốc song song ChromaDB
Tất cả 3 admin ingest endpoints giờ đây **tự động upload file lên MinIO** trước khi embed vào ChromaDB.

| Agent | Bucket MinIO | Collection ChromaDB |
|-------|-------------|---------------------|
| IT Study | `it-materials` | `it_knowledge_base` |
| Plagiarism | `academic-sources` | `academic_sources` |
| Research NCKH | `research-papers` | `nghien_cuu_khoa_hoc` |

**Files đã sửa:**
- `server/core/minio_client.py` — Thêm method `upload_bytes()` cho upload từ memory
- `server/routers/it_study_router.py` — Admin ingest: lưu MinIO → embed ChromaDB
- `server/routers/bav_plagiarism_router.py` — Admin ingest: lưu MinIO → embed ChromaDB
- `server/routers/bav_research_router.py` — Thêm mới endpoint `POST /admin/ingest` + MinIO

#### 2. 📚 Seed Dữ liệu Học bổng
Đã seed thành công 6 học bổng thật 2026 vào `hvnh_scholarships`:
```powershell
$env:PYTHONPATH="d:\Graduation_Thesis"
python -m server.services.scholarship_ingest
# Output: ✅ Thành công: 6 | Thất bại: 0
```

#### 3. 🔐 Fix Login "Not Found"
**Root cause:** Frontend gọi `http://localhost:8000/auth/login` (thiếu `/api/v1` prefix).

**File đã sửa:** `client/alothanh/src/pages/Login.tsx`
```tsx
// TRƯỚC (sai — 404)
const API_BASE = process.env.REACT_APP_API_URL || "http://localhost:8000";

// SAU (đúng — 200 OK)
const API_BASE = (process.env.REACT_APP_API_URL || "http://localhost:8000") + "/api/v1";
```

#### 4. 🔀 Fix Frontend Proxy — HTTP 404 khi gọi API
**Root cause:** `package.json` không có `"proxy"` field → relative URL `/api/v1/...` không được forward tới backend.

**Giải pháp:** Tạo `client/alothanh/src/setupProxy.js` (thay vì dùng `"proxy"` trong `package.json` gây bug với react-scripts 5.x):
```js
// client/alothanh/src/setupProxy.js
const { createProxyMiddleware } = require("http-proxy-middleware");
module.exports = function(app) {
  app.use("/api/v1", createProxyMiddleware({
    target: "http://localhost:8000",
    changeOrigin: true,
  }));
};
```

#### 5. ⚡ Tối ưu Job Agent — Giảm thời gian chờ
**Vấn đề:** Critic quá strict → reject aggregator sites → retry 3 lần → user chờ ~20s.

**Files đã sửa:** `server/agents/bav_job_agent.py`
- Nới lỏng `CRITIC_PROMPT`: chỉ REJECT nếu TẤT CẢ kết quả là aggregator
- Giảm max retry: `3 lần → 1 lần` (tiết kiệm ~10-15s)
- Thêm `friendly_message` trong `tool_start` events

**File đã sửa:** `client/alothanh/src/apis/chatApi.tsx`
- Xử lý `tool_start` event → hiển thị loading message thân thiện:
  - `🔍 Đang tìm kiếm việc làm phù hợp...`
  - `📄 Đang đọc chi tiết Job Description...`
  - `🧠 Đang phân tích độ phù hợp CV...`

---

## 🚀 Hướng dẫn DevOps — Deploy các thay đổi

### Bước 1: Pull code mới nhất (nếu dùng Git)
```bash
git pull origin main
# hoặc branch của bạn
```

### Bước 2: Restart Backend (bắt buộc)
Backend đọc lại code khi restart — không cần build:
```powershell
# Dừng backend cũ (Ctrl+C), sau đó:
$env:PYTHONPATH="d:\Graduation_Thesis"
d:\Graduation_Thesis\.venv\Scripts\python.exe server\main.py
```
> ⚠️ **Quan trọng**: MinIO phải đang chạy! Kiểm tra `docker compose ps`.

### Bước 3: Restart Frontend (bắt buộc do thay đổi proxy)
`setupProxy.js` chỉ có hiệu lực khi **restart** react-scripts (hot-reload không đủ):
```powershell
# 1. Dừng npm start (Ctrl+C)
# 2. Chạy lại từ đúng thư mục:
cd d:\Graduation_Thesis\client\alothanh
npm start
```
> ✅ Proxy tự động forward `/api/v1/*` → `http://localhost:8000`

### Bước 4: Tạo MinIO Buckets (lần đầu deploy)
Buckets sẽ tự tạo khi upload lần đầu (code có `create_bucket_if_not_exists`), tuy nhiên có thể tạo thủ công qua MinIO Console `http://localhost:9001`:

| Bucket | Access Policy |
|--------|---------------|
| `it-materials` | private |
| `academic-sources` | private |
| `research-papers` | private |

Hoặc tạo qua API:
```bash
# Upload thử để trigger tự tạo bucket
curl -X POST http://localhost:8000/api/v1/agents/it-study/admin/ingest \
  -F "file=@test.pdf" \
  -F "subject=test" \
  -F "doc_type=giao_trinh"
```

### Bước 5: Upload tài liệu theo từng Agent

**IT Study — Upload giáo trình:**
```bash
curl -X POST http://localhost:8000/api/v1/agents/it-study/admin/ingest \
  -F "file=@GiaoTrinhLTHDT.pdf" \
  -F "subject=lap_trinh_huong_doi_tuong" \
  -F "doc_type=giao_trinh"
```

**Plagiarism — Upload tài liệu đối soát:**
```bash
curl -X POST http://localhost:8000/api/v1/agents/plagiarism/admin/ingest \
  -F "file=@DoAnMau.pdf" \
  -F "source_type=do_an" \
  -F "author=Nguyen Van A" \
  -F "year=2025"
```

**Research NCKH — Upload bài báo (mới):**
```bash
curl -X POST http://localhost:8000/api/v1/agents/research/admin/ingest \
  -F "file=@BaiBaoFintech.pdf" \
  -F "title=Tac dong cua Fintech den NHTM" \
  -F "author=Nguyen Van B" \
  -F "year=2025" \
  -F "topic=fintech" \
  -F "doc_type=research_paper"
```

**Hoặc upload cả folder bằng script:**
```powershell
# Upload folder IT Study
$env:PYTHONPATH="d:\Graduation_Thesis"
d:\Graduation_Thesis\.venv\Scripts\python.exe scripts\upload_folder.py `
  --agent it_study `
  --folder "D:\TaiLieu\CNTT" `
  --recursive

# Upload folder NCKH (sẽ update script)
d:\Graduation_Thesis\.venv\Scripts\python.exe scripts\upload_folder.py `
  --agent plagiarism `
  --folder "D:\TaiLieu\DoAn"
```

### Bước 6: Seed dữ liệu học bổng
```powershell
$env:PYTHONPATH="d:\Graduation_Thesis"
d:\Graduation_Thesis\.venv\Scripts\python.exe -m server.services.scholarship_ingest
```

### Bước 7: Kiểm tra toàn bộ hệ thống
```powershell
# Kiểm tra backend healthy
curl http://localhost:8000/health

# Kiểm tra tất cả collections ChromaDB
curl http://localhost:8000/api/v1/pipeline/collections

# Kiểm tra MinIO buckets (qua Admin UI)
# Truy cập: http://localhost:9001
# Login: minioadmin / minioadmin
```

### Bước 8: Xem Dashboard Giám sát
```powershell
$env:PYTHONPATH="d:\Graduation_Thesis"
d:\Graduation_Thesis\.venv\Scripts\streamlit.exe run dashboard\monitor.py
# Truy cập: http://localhost:8501
```

### Checklist Deploy ✅

```
□ Docker services đang chạy (ChromaDB, PostgreSQL, MinIO)
□ Backend restart sau khi pull code
□ Frontend restart để apply proxy mới (setupProxy.js)
□ Buckets MinIO đã tạo (it-materials, academic-sources, research-papers)
□ Học bổng đã seed (scholarship_ingest.py)
□ Tài liệu IT Study đã upload vào it_knowledge_base
□ Tài liệu đối soát đã upload vào academic_sources
□ Dashboard hiển thị số chunks > 0 cho tất cả collections
□ Test login với sinh viên: b.tt23@hvnh.edu.vn / Hvnh@2024
□ Test Job Agent với CV upload → không còn HTTP 404
```

---

### ⚠️ Lưu ý khi deploy lên Production / VPS

1. **Proxy chỉ dùng cho Development** — khi build production (`npm run build`), cần config Nginx reverse proxy:
```nginx
location /api/v1/ {
    proxy_pass http://localhost:8000/api/v1/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    # Cho SSE streaming:
    proxy_buffering off;
    proxy_cache off;
}
```

2. **MinIO production** — nên dùng presigned URLs thay vì expose trực tiếp:
```python
# Tạo presigned URL download (7 ngày)
url = minio_client.client.presigned_get_object("it-materials", "subject/file.pdf", expires=timedelta(days=7))
```

3. **Biến môi trường Frontend** — tạo `.env.production`:
```env
REACT_APP_API_URL=https://your-domain.com
```

---

*Cập nhật lần cuối: 09/04/2026 — v6.1*

---

## 📋 Changelog — 17/04/2026 (Admin Data Sync & Security Hardening)

### ✅ Những gì đã thực hiện trong phiên này

#### 1. 🗑️ Xóa hoàn toàn Mock Data khỏi Admin Portal

Trước đây toàn bộ trang Admin dùng dữ liệu giả (hardcoded). Nay đã kết nối 100% với backend thực.

| Component | Mock data đã xóa | API thực thay thế |
|-----------|-----------------|-------------------|
| `Overview.tsx` | `CHAT_TREND[]`, `USER_TREND[]`, `AGENTS[]`, `SERVICES[]` | `GET /admin/overview` + `GET /admin/overview/service-health` (auto-refresh 60s) |
| `AgentMonitor.tsx` | `MOCK_STATS`, `MOCK_LOGS` | `GET /admin/agents/stats` + `GET /admin/agents/logs` (auto-refresh 30s) |
| `EventsManagement.tsx` | `MOCK_EVENTS[]`, `MOCK_SCHOLARSHIPS[]` | Full CRUD: `GET/POST/PATCH/DELETE /admin/events` và `/admin/scholarships` |
| `UserManagement.tsx` | Stat cards tính từ trang hiện tại (sai khi paginate) | Lấy totals từ `GET /admin/overview` — đúng toàn DB |
| `Settings.tsx` | Giá trị hardcoded (localhost, v5.0.0...) | Load từ `GET /admin/settings`, PUT khi save |

**Files đã sửa:**
- `client/alothanh/src/admincomponents/Overview.tsx` — rewrite hoàn toàn
- `client/alothanh/src/admincomponents/AgentMonitor.tsx` — rewrite hoàn toàn
- `client/alothanh/src/admincomponents/EventsManagement.tsx` — rewrite hoàn toàn
- `client/alothanh/src/admincomponents/UserManagement.tsx` — fix stat cards
- `client/alothanh/src/admincomponents/Settings.tsx` — kết nối API thực

---

#### 2. 🔒 Security Hardening — 7 lỗ hổng đã vá

##### [CRITICAL-1] Admin API không có authentication
**Trước:** `router = APIRouter(prefix="/admin")` — không guard, ai có URL là vào được.

**Sau:** Inject `require_admin` toàn cục:
```python
# server/routers/admin/__init__.py
router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_admin)],  # ← BẮT BUỘC JWT admin
)
```

**File mới tạo:** `server/core/security.py` — chứa `get_current_user`, `require_admin`.

---

##### [CRITICAL-2] Frontend admin guard giả mạo được
**Trước:** Chỉ check `localStorage.getItem("auth_role") === "admin"` → mở DevTools gõ `localStorage.setItem("auth_role","admin")` là vào được.

**Sau:** `RequireAdmin` component gọi `GET /auth/me` để verify với server trước khi render:
```tsx
// client/alothanh/src/index.tsx
const ok = await verifyAdminToken(); // calls /auth/me, checks role từ DB
if (!ok) { clearAuth(); redirect("/login"); }
```

---

##### [CRITICAL-3] `/auth/me` lộ token qua URL query param
**Trước:** `GET /auth/me?token=xxx` → token lộ trong browser history, server logs, Nginx access logs.

**Sau:** Dùng `Authorization: Bearer <token>` header (RFC 6750 compliant).

---

##### [CRITICAL-4] SECRET_KEY yếu
**Trước:** `SECRET_KEY=your-super-secret-key-change-it` → dễ forge JWT với role=admin.

**Sau:** Key 128-char cryptographically random. Xem hướng dẫn devops bên dưới để sinh key mới.

---

##### [HIGH-1] Pydantic schemas không validate input
**Trước:** Không có validator → XSS qua HTML trong `title`, mass-assignment role bất kỳ.

**Sau:** `server/routers/admin/schemas.py` có validators toàn diện:
- `EmailStr` cho email
- HTML tag rejection (`<script>` blocked)
- Role whitelist: `{"student", "admin", "staff"}`
- GPA range: `0.0–4.0`
- Capacity range: `1–100,000`

---

##### [HIGH-2] CORS quá rộng
**Trước:** `allow_methods=["*"]`, `allow_headers=["*"]` → attack surface rộng.

**Sau:**
```python
allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
allow_headers=["Authorization", "Content-Type", "Accept", "X-Requested-With"],
```

---

##### [MEDIUM-1] Swagger/OpenAPI docs public trong production
**Sau:** Tắt hoàn toàn khi `ENVIRONMENT=production`:
```python
# server/main.py
IS_PRODUCTION = os.getenv("ENVIRONMENT", "development").lower() == "production"
app = FastAPI(
    docs_url=None if IS_PRODUCTION else "/api/v1/docs",
    ...
)
```

**Bonus:** Thêm `SecurityHeadersMiddleware` — tự động add vào mọi response:
- `X-Frame-Options: DENY` (chống clickjacking)
- `X-Content-Type-Options: nosniff`
- `X-XSS-Protection: 1; mode=block`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Strict-Transport-Security` (chỉ khi production + HTTPS)

---

**Files đã sửa trong đợt security:**
```
server/core/security.py          ← FILE MỚI — JWT guards
server/routers/admin/__init__.py ← Thêm global Depends(require_admin)
server/routers/admin/schemas.py  ← Strict Pydantic validators
server/routers/auth_router.py    ← /auth/me dùng Bearer header
server/main.py                   ← CORS tighten + Security headers + docs lock
client/alothanh/src/index.tsx    ← RequireAdmin server-verified
.env                             ← SECRET_KEY strong + ENVIRONMENT flag
```

---

## 🚀 Hướng dẫn DevOps — Deploy Production (v6.2)

> 📌 **Dành riêng cho DevOps team.** Đọc kỹ toàn bộ trước khi chạy lệnh nào.

---

### Bước 0: Yêu cầu hạ tầng

| Dịch vụ | Phiên bản | Ghi chú |
|---------|-----------|---------|
| Docker & Docker Compose | ≥ 24.x | Bắt buộc |
| Python | 3.10+ | `.venv` đi kèm |
| Node.js | ≥ 18.x | Build frontend |
| Nginx | ≥ 1.24 | Reverse proxy + TLS |
| PostgreSQL | 14 (trong Docker) | Port 5436 |
| ChromaDB | latest (trong Docker) | Port 8005 |
| MinIO | RELEASE.2024+ | Port 9005 |

---

### Bước 1: Clone code & cấu hình `.env`

```bash
git clone <repo-url>
cd Graduation_Thesis
```

Tạo file `.env` **mới** dựa trên `.env.example`. **Không dùng `.env` development**:

```env
# ── Database ──────────────────────────────────────────────────────────────
DATABASE_URL=postgresql://hvnh_user:STRONG_DB_PASS@localhost:5436/hvnh_agent_db

# ── ChromaDB ──────────────────────────────────────────────────────────────
CHROMA_DB_HOST=localhost
CHROMA_DB_PORT=8005
CHROMA_DB_COLLECTION=hvnh_knowledge_base

# ── MinIO ─────────────────────────────────────────────────────────────────
MINIO_ENDPOINT=localhost:9005
MINIO_ACCESS_KEY=hvnh_minio_admin          # ← ĐỔI, không dùng minioadmin
MINIO_SECRET_KEY=STRONG_MINIO_PASS         # ← ĐỔI, ≥ 16 ký tự
MINIO_BUCKET_NAME=hvnh-documents
MINIO_SECURE=False                          # True nếu MinIO có TLS

# ── Security (BẮT BUỘC thay trước deploy) ────────────────────────────────
# Sinh key: python -c "import secrets; print(secrets.token_hex(64))"
SECRET_KEY=<PASTE_OUTPUT_CUA_LENH_TREN_VAO_DAY>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480

# ── QUAN TRỌNG: bật production mode ──────────────────────────────────────
ENVIRONMENT=production
# → Khi production: Swagger docs bị tắt, HSTS header bật

# ── AI APIs ───────────────────────────────────────────────────────────────
OPENAI_API_KEY=sk-...
TAVILY_API_KEY=tvly-...

# ── n8n ───────────────────────────────────────────────────────────────────
N8N_SCRAPE_WEBHOOK_URL=https://your-n8n.domain/webhook/scrape-jd
N8N_SEND_EMAIL_WEBHOOK_URL=https://your-n8n.domain/webhook/send-cv

# ── Telegram (optional) ───────────────────────────────────────────────────
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...
```

> ⚠️ **Tuyệt đối không commit `.env` lên Git.** File `.gitignore` đã block, nhưng kiểm tra lại bằng `git status`.

---

### Bước 2: Sinh SECRET_KEY mạnh

```bash
# Chạy trên server production (KHÔNG dùng key dev):
python3 -c "import secrets; print(secrets.token_hex(64))"
# Copy output → paste vào SECRET_KEY= trong .env
```

---

### Bước 3: Khởi động Docker services

```bash
# Khởi động PostgreSQL, ChromaDB, MinIO
docker compose up -d

# Kiểm tra tất cả đang healthy:
docker compose ps
# Expected: postgres ✓, chromadb ✓, minio ✓
```

---

### Bước 4: Cài Python dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate  # Linux/Mac
# Hoặc: .\.venv\Scripts\activate  # Windows

pip install -r server/requirements.txt
```

---

### Bước 5: Chạy Backend FastAPI

```bash
# Production — dùng gunicorn/uvicorn workers
PYTHONPATH=$(pwd) .venv/bin/uvicorn server.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 2 \
  --proxy-headers \
  --forwarded-allow-ips='*'

# Hoặc dùng gunicorn:
# PYTHONPATH=$(pwd) .venv/bin/gunicorn server.main:app \
#   -w 2 -k uvicorn.workers.UvicornWorker \
#   --bind 0.0.0.0:8000
```

> ✅ Verify: `curl http://localhost:8000/health` → `{"status":"healthy"}`

---

### Bước 6: Build Frontend React

```bash
cd client/alothanh

# Tạo .env.production:
echo "REACT_APP_API_URL=https://your-domain.com/api/v1" > .env.production

# Build production bundle:
npm install
npm run build
# Output → client/alothanh/build/
```

---

### Bước 7: Cấu hình Nginx

```nginx
# /etc/nginx/sites-available/bavassistant
server {
    listen 80;
    server_name bavassistant.io.vn;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name bavassistant.io.vn;

    ssl_certificate     /etc/letsencrypt/live/bavassistant.io.vn/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/bavassistant.io.vn/privkey.pem;
    ssl_protocols       TLSv1.2 TLSv1.3;
    ssl_ciphers         HIGH:!aNULL:!MD5;

    # React SPA
    root /path/to/Graduation_Thesis/client/alothanh/build;
    index index.html;

    # SPA fallback
    location / {
        try_files $uri /index.html;
    }

    # FastAPI
    location /api/v1/ {
        proxy_pass         http://127.0.0.1:8000/api/v1/;
        proxy_http_version 1.1;
        proxy_set_header   Host $host;
        proxy_set_header   X-Real-IP $remote_addr;
        proxy_set_header   X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header   X-Forwarded-Proto $scheme;

        # SSE streaming (bắt buộc cho chat agents)
        proxy_buffering    off;
        proxy_cache        off;
        proxy_read_timeout 300s;
        chunked_transfer_encoding on;
    }
}
```

```bash
# Apply config:
sudo ln -s /etc/nginx/sites-available/bavassistant /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx

# TLS (Let's Encrypt):
sudo certbot --nginx -d bavassistant.io.vn
```

---

### Bước 8: Đổi credentials MinIO (bắt buộc)

```bash
# Vào MinIO console: http://your-server:9001
# Admin → Identity → Users → Tạo user mới với policy readwrite
# Xóa user minioadmin mặc định
# Cập nhật MINIO_ACCESS_KEY và MINIO_SECRET_KEY trong .env
```

---

### Bước 9: Đổi mật khẩu PostgreSQL (bắt buộc)

```bash
docker exec -it hvnh_postgres psql -U postgres -c \
  "ALTER USER postgres PASSWORD 'STRONG_NEW_PASSWORD';"

# Cập nhật DATABASE_URL trong .env
```

---

### Bước 10: Tạo admin user đầu tiên

```bash
# Chạy script seed admin (chỉ lần đầu):
PYTHONPATH=$(pwd) python3 -c "
from server.core.database import SessionLocal
from server.models.users import User
from passlib.context import CryptContext
import uuid

db = SessionLocal()
pwd = CryptContext(schemes=['bcrypt'])
admin = User(
    id=uuid.uuid4(),
    email='admin@hvnh.edu.vn',
    full_name='Admin HVNH',
    password_hash=pwd.hash('AdminHVNH@2026'),  # ← ĐỔI SAU KHI LOGIN
    role='admin',
    is_active=True,
)
db.add(admin)
db.commit()
print('✅ Admin created')
"
```

> ⚠️ **Đổi mật khẩu ngay sau lần đăng nhập đầu tiên** qua trang Settings → Security.

---

### Bước 11: Rate limiting cho `/auth/login` (chống brute-force)

Thêm vào Nginx config:
```nginx
# Giới hạn 5 request/phút cho login endpoint
limit_req_zone $binary_remote_addr zone=login:10m rate=5r/m;

location /api/v1/auth/login {
    limit_req zone=login burst=3 nodelay;
    proxy_pass http://127.0.0.1:8000/api/v1/auth/login;
    # ... các proxy headers như trên
}
```

---

### Bước 12: Kiểm tra bảo mật sau deploy

```bash
# 1. Verify Swagger docs bị tắt (phải trả 404):
curl -I https://bavassistant.io.vn/api/v1/docs
# Expected: HTTP 404

# 2. Verify admin endpoint yêu cầu auth (phải trả 401):
curl -I https://bavassistant.io.vn/api/v1/admin/users
# Expected: HTTP 401 Unauthorized

# 3. Verify security headers có đủ:
curl -I https://bavassistant.io.vn | grep -E "X-Frame|X-Content|Strict-Transport"
# Expected: X-Frame-Options: DENY
#           X-Content-Type-Options: nosniff
#           Strict-Transport-Security: max-age=31536000...

# 4. Verify giả mạo role không vào được admin:
# Thử mở DevTools → Console:
# localStorage.setItem("auth_role","admin")
# Reload → phải bị redirect về /login (server verify fail)

# 5. Test login thật sự:
curl -X POST https://bavassistant.io.vn/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@hvnh.edu.vn","password":"AdminHVNH@2026"}'
# Expected: {"access_token":"ey...","role":"admin",...}
```

---

### ✅ Checklist Deploy Production

```
□ .env production đã tạo (KHÔNG dùng .env dev)
□ SECRET_KEY đã sinh bằng secrets.token_hex(64) — KHÔNG dùng placeholder
□ ENVIRONMENT=production — Swagger docs sẽ bị tắt
□ Docker services đang chạy: postgres ✓ chromadb ✓ minio ✓
□ Mật khẩu PostgreSQL đã đổi khỏi "postgres"
□ MinIO credentials đã đổi khỏi "minioadmin"
□ Backend chạy uvicorn với --proxy-headers
□ Frontend build với REACT_APP_API_URL=https://...
□ Nginx config: HTTPS redirect ✓, proxy_pass ✓, proxy_buffering off ✓
□ TLS cert (Let's Encrypt) đã install
□ Rate limiting /auth/login bật trong Nginx
□ Admin user đã tạo, đã đổi mật khẩu mặc định
□ Kiểm tra: GET /api/v1/docs → 404 (docs tắt)
□ Kiểm tra: GET /api/v1/admin/users → 401 (auth guard hoạt động)
□ Kiểm tra: Security headers có đủ X-Frame-Options, HSTS
□ Seed dữ liệu: scholarship_ingest.py, event_ingest.py đã chạy
□ ChromaDB collections có dữ liệu (pipeline/collections endpoint)
□ Test login admin → vào được dashboard
□ Test login sinh viên → vào được /chat, không vào được /admin
```

---

### ⚠️ Những điều DevOps KHÔNG được làm

```
✗ KHÔNG commit file .env lên Git
✗ KHÔNG để docs_url mở trong production (đã fix nhưng verify lại)
✗ KHÔNG dùng SECRET_KEY placeholder "your-super-secret-key-change-it"
✗ KHÔNG để PostgreSQL/MinIO dùng credentials mặc định
✗ KHÔNG expose port 8005 (ChromaDB) hay 5436 (Postgres) ra public internet
✗ KHÔNG tắt require_admin dependency trong admin/__init__.py
```

---

## 🚀 Hướng dẫn Deployment cho DevOps (Cập nhật 17/04/2026)

Hệ thống đã được gia cố tính tin cậy (reliability) và bảo mật (security). Dưới đây là các lưu ý quan trọng và các công việc DevOps cần thực hiện trong quá trình Deploy:

### 1. Các thành phần đã được nâng cấp (Ready for Prod)
- **Data Pipeline:** Đã cấu hình retry exponential (3 lần) khi đẩy file lên **MinIO** để tránh fail do nghẽn mạng tạm thời.
- **RAG Engine:** 
  - Bổ sung **LRU Cache (5 phút)** để tránh query lại database (ChromaDB) với các câu hỏi semantic trùng lặp.
  - Tối ưu Metadata Filtering (tham số `where`) cho tất cả các Agents (`bav_event_agent`, `bav_scholarship_agent`) để đảm bảo không bị lẫn lộn nguồn dữ liệu.
- **Monitoring:** 
  - Đã tích hợp API endpoints kiểm tra Health Check cho PostgreSQL, ChromaDB và MinIO tại Dashboard.
  - Streamlit Dashboard đã được thêm tab **"Pipeline Test"** để theo dõi luồng OCR -> Chunk -> Vectorize.
- **Docker Compose:** Cập nhật `docker-compose.yml` bổ sung `healthcheck` trên PostgreSQL, ChromaDB, MinIO, đồng thời các container BE, Kong sẽ có `depends_on` kèm điều kiện `condition: service_healthy`.

### 2. DevOps to-dos (Các bước phải chuẩn bị)
1. **Môi trường & Biến Môi trường (.env):**
    - Kiểm tra `MINIO_SECRET_KEY` và `POSTGRES_PASSWORD`. Tuyệt đối không dùng thông tin mặc định. Đảm bảo cấu hình `.env` cho Production khớp với `docker-compose.yml`.
    - Trỏ `CORS` origins đúng với domain thật của FE. Kiểm tra dòng `allow_origins` trong `server/main.py` để không mở `*` ngoài ý muốn.
2. **Khởi chạy hệ thống:**
    - Deploy lệnh: `docker compose up --build -d`
    - Quan sát log các bước init của minio và postgres, đảm bảo health checks đánh dấu `healthy`.
3. **Data Replication (Tùy chọn):** Nạp dữ liệu cứng ban đầu cho ChromaDB qua các API endpoints đã hỗ trợ nếu deploy trên server trống (ví dụ bấm nút Nạp trong Dashboard Pipeline Menu hoặc chạy `python scripts/integration_test.py` để kiểm lại).
4. **Nginx Reverse Proxy:** Xem và dùng file `nginx.conf` với chứng chỉ Let's Encrypt được chèn ngầm để bọc SSL cho cả hệ thống.

---

*Cập nhật lần cuối: 17/04/2026 — v7.0 Stability & Pipeline Readiness*
