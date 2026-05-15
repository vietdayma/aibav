# Skill 02 — Naming Convention

> **Quan trọng**: Tuân thủ 100% các quy tắc đặt tên để đảm bảo consistency.
> AI agent phải check các quy tắc này TRƯỚC khi tạo bất kỳ file/class/function mới.

---

## 1. Python Files & Modules

### Quy tắc
| Loại | Pattern | Ví dụ |
|------|---------|-------|
| Agent file | `bav_{domain}_agent.py` | `bav_regulation_agent.py` |
| Router file | `bav_{domain}_router.py` | `bav_scholarship_router.py` |
| Service file | `{domain}_{action}.py` | `scholarship_ingest.py`, `job_indexer.py` |
| Core module | `{purpose}.py` | `config.py`, `security.py` |
| Tool file | `{agent_name}_tools.py` trong `agents/tools/` | `regulation_tools.py` |

### Prefix BAV
- Tất cả agent files, router files **BẮT BUỘC** dùng prefix `bav_`
- Ví dụ đúng: `bav_event_agent.py`, `bav_job_router.py`
- Ví dụ sai: `event_agent.py`, `job_router.py`, `agent_job.py`

---

## 2. Python Classes & Functions

### Classes
```python
# ✅ ĐÚNG — PascalCase
class RegulationState(TypedDict): ...
class ScholarshipIngestService: ...

# ❌ SAI
class regulation_state: ...
class scholarshipIngestService: ...
```

### Functions
```python
# ✅ ĐÚNG — snake_case
async def chat_with_regulation_agent(query: str) -> dict: ...
def embed_and_upsert(collection_name: str, ...) -> int: ...

# ❌ SAI
async def ChatWithRegulationAgent(): ...
def EmbedAndUpsert(): ...
```

### Logger
```python
# ✅ ĐÚNG — Luôn dùng setup_logger với prefix chuẩn
from server.core.logging_config import setup_logger

logger = setup_logger("agent.regulation")    # agent.*
logger = setup_logger("service.job_indexer") # service.*
logger = setup_logger("router.scholarship")  # router.*
```

---

## 3. ChromaDB Collection Names

> ⚠️ **CRITICAL**: Collection names phải dùng `settings.COLLECTION_*` — KHÔNG bao giờ hardcode string.

### Convention: `BAV_PascalCase`
```python
# ✅ ĐÚNG — Dùng từ Settings
from server.core.config import settings

collection = settings.COLLECTION_REGULATIONS      # → "BAV_Regulations"
collection = settings.COLLECTION_EVENTS           # → "BAV_Events"
collection = settings.COLLECTION_SCHOLARSHIPS     # → "BAV_Scholarships"

# ❌ SAI — Hardcode string
collection = "regulations"
collection = "bav_regulations"
collection = "Regulations"
```

### Bảng Collection Names
| Settings Key | Collection Name | Dùng cho Agent |
|---|---|---|
| `COLLECTION_KNOWLEDGE` | `BAV_Knowledge_Base` | General knowledge |
| `COLLECTION_REGULATIONS` | `BAV_Regulations` | Regulation Agent |
| `COLLECTION_ACADEMIC` | `BAV_Academic_Sources` | Research Agent |
| `COLLECTION_IT_KNOWLEDGE` | `BAV_IT_Knowledge_Base` | IT Study Agent |
| `COLLECTION_EVENTS` | `BAV_Events` | Event tools |
| `COLLECTION_SCHOLARSHIPS` | `BAV_Scholarships` | Scholarship Agent |
| `COLLECTION_RESEARCH` | `BAV_Research_Papers` | Research Agent |
| `COLLECTION_JOB_JD` | `BAV_Job_JD_Cache` | Job Agent |
| `COLLECTION_CV_CACHE` | `BAV_User_CV_Cache` | Job Agent (CV) |

---

## 4. API Endpoints

### URL Pattern: `/api/v1/agents/{agent_name}/{action}`

```
✅ ĐÚNG:
POST  /api/v1/agents/regulation/chat/stream
POST  /api/v1/agents/job/chat/stream
POST  /api/v1/agents/research/chat/stream
GET   /api/v1/agents/regulation/info
POST  /api/v1/agents/regulation/documents/ingest
GET   /api/v1/admin/users
POST  /api/v1/pipeline/ingest/regulation

❌ SAI:
POST  /api/v1/quy-che/chat
POST  /api/v1/job_agent/stream_chat
GET   /api/v1/admin_users
```

### Tags cho Swagger
```python
# ✅ ĐÚNG
router = APIRouter(prefix="/agents/regulation", tags=["Regulation Agent"])
router = APIRouter(prefix="/admin/users", tags=["Admin - Users"])
router = APIRouter(prefix="/pipeline", tags=["Data Pipeline"])
```

---

## 5. LangGraph Nodes

```python
# ✅ ĐÚNG — Tên node theo chức năng, snake_case
workflow.add_node("agent", orchestrator_node)
workflow.add_node("tools", ToolNode(TOOLS))
workflow.add_node("critic", critic_node)
workflow.add_node("extract_sources", extract_sources)

# ❌ SAI
workflow.add_node("AgentNode", ...)
workflow.add_node("node1", ...)
workflow.add_node("myTools", ...)
```

---

## 6. TypeScript Frontend

### Components
```typescript
// ✅ ĐÚNG — PascalCase
const RegulationChat: React.FC<Props> = () => { ... }
const ScholarshipCard: React.FC<Props> = () => { ... }

// ❌ SAI
const regulationChat = () => { ... }
const scholarship_card = () => { ... }
```

### Interfaces & Types
```typescript
// ✅ ĐÚNG — PascalCase, prefix I cho interface
interface ChatMessage { role: "user" | "assistant"; content: string; }
interface AgentResponse { response: string; sources: Source[]; }
type AgentType = "regulation" | "job" | "research" | "major" | "general";

// ❌ SAI
interface chat_message { ... }
type agenttype = string;
```

### API Service functions
```typescript
// ✅ ĐÚNG — camelCase, verb prefix
async function streamRegulationChat(query: string, history: ChatMessage[]) { ... }
async function fetchUserProfile(userId: string) { ... }
async function uploadDocument(file: File, agentType: AgentType) { ... }
```

---

## 7. Environment Variables (`.env`)

```bash
# ✅ ĐÚNG — SCREAMING_SNAKE_CASE
DATABASE_URL=postgresql://...
OPENAI_API_KEY=sk-...
CHROMA_DB_HOST=localhost
COLLECTION_REGULATIONS=BAV_Regulations

# ❌ SAI
databaseUrl=...
openai_key=...
chromaHost=...
```

---

## 8. Git Commit Messages

```
# Format: <type>(<scope>): <mô tả ngắn>
# Type: feat | fix | refactor | docs | chore | test | style | perf

✅ ĐÚNG:
feat(regulation-agent): add critic node for RAG validation
fix(chromadb): use settings.COLLECTION_* to prevent collection name errors
docs(ai-skills): create coding convention for agents
refactor(embedding-engine): extract BM25 to separate utility function
perf(router): reduce latency by caching major_code lookup

❌ SAI:
update code
fix bug
added feature
WIP
```
