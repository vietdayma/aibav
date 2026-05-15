# Skill 09 — Frontend Convention (React + TypeScript)

> Frontend là React 18 + TypeScript + Vite.
> Tất cả giao tiếp với backend qua SSE streaming endpoint `/chat/stream`.

---

## 1. TypeScript Type Definitions

### File: `src/types/agent.ts`
```typescript
// Agent types phải sync với bav_router_agent.py
export type AgentType = "regulation" | "job" | "research" | "major" | "general";

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  timestamp?: string;
}

export interface Source {
  title: string;
  type: string;
  url?: string;
}

export interface AgentResponse {
  response: string;
  sources: Source[];
  tool_calls: ToolCall[];
  agent_used?: AgentType;
}

export interface ToolCall {
  tool: string;
  args: Record<string, string>;
}

// SSE Event types — phải sync với stream_*_agent() yields
export type SSEEventType = "token" | "tool_start" | "tool_end" | "sources" | "done" | "error";

export interface SSEEvent {
  type: SSEEventType;
  content?: string;         // for "token"
  tool?: string;            // for "tool_start", "tool_end"
  args?: Record<string, string>; // for "tool_start"
  output_preview?: string;  // for "tool_end"
  sources?: Source[];       // for "sources"
  tool_calls?: ToolCall[];  // for "done"
  message?: string;         // for "error"
}
```

### File: `src/types/user.ts`
```typescript
export type UserRole = "student" | "admin";

export interface User {
  id: string;              // UUID
  email: string;
  full_name: string;
  student_id?: string;     // MSV — mã sinh viên
  major_code?: string;     // VD: "FIN02"
  role: UserRole;
  is_active: boolean;
  created_at: string;      // ISO datetime string
}

export interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
}
```

---

## 2. SSE Streaming Client Hook

### File: `src/hooks/useAgentStream.ts`
```typescript
import { useState, useCallback, useRef } from "react";
import { SSEEvent, ChatMessage, Source, ToolCall } from "../types/agent";

const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

// Map agent type → endpoint URL
const AGENT_ENDPOINTS: Record<string, string> = {
  regulation: "/api/v1/agents/regulation/chat/stream",
  job: "/api/v1/agents/job/chat/stream",
  research: "/api/v1/agents/research/chat/stream",
  "it-study": "/api/v1/agents/it-study/chat/stream",
  scholarship: "/api/v1/agents/scholarship/chat/stream",
};

export function useAgentStream(agentType: string) {
  const [isStreaming, setIsStreaming] = useState(false);
  const [streamContent, setStreamContent] = useState("");
  const [sources, setSources] = useState<Source[]>([]);
  const [toolCalls, setToolCalls] = useState<ToolCall[]>([]);
  const [activeTools, setActiveTools] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const streamChat = useCallback(
    async (query: string, chatHistory: ChatMessage[]) => {
      // Abort previous stream if still running
      if (abortRef.current) {
        abortRef.current.abort();
      }
      abortRef.current = new AbortController();

      setIsStreaming(true);
      setStreamContent("");
      setSources([]);
      setToolCalls([]);
      setActiveTools([]);
      setError(null);

      const endpoint = AGENT_ENDPOINTS[agentType] || AGENT_ENDPOINTS.regulation;

      try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            // Authorization: `Bearer ${token}`, // nếu cần auth
          },
          body: JSON.stringify({
            query,
            chat_history: chatHistory,
          }),
          signal: abortRef.current.signal,
        });

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const reader = response.body!.getReader();
        const decoder = new TextDecoder();

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          const text = decoder.decode(value, { stream: true });
          const lines = text.split("\n");

          for (const line of lines) {
            if (!line.startsWith("data: ")) continue;
            const jsonStr = line.slice(6).trim();
            if (!jsonStr) continue;

            try {
              const event: SSEEvent = JSON.parse(jsonStr);
              handleSSEEvent(event);
            } catch (e) {
              console.warn("Failed to parse SSE event:", jsonStr);
            }
          }
        }
      } catch (err: any) {
        if (err.name !== "AbortError") {
          const msg = err.message || "Lỗi kết nối, vui lòng thử lại";
          setError(msg);
        }
      } finally {
        setIsStreaming(false);
      }

      function handleSSEEvent(event: SSEEvent) {
        switch (event.type) {
          case "token":
            setStreamContent((prev) => prev + (event.content || ""));
            break;

          case "tool_start":
            setActiveTools((prev) => [...prev, event.tool || "unknown"]);
            break;

          case "tool_end":
            setActiveTools((prev) =>
              prev.filter((t) => t !== event.tool)
            );
            break;

          case "sources":
            setSources(event.sources || []);
            break;

          case "done":
            setToolCalls(event.tool_calls || []);
            break;

          case "error":
            setError(event.message || "Đã xảy ra lỗi");
            break;
        }
      }
    },
    [agentType]
  );

  const abortStream = useCallback(() => {
    abortRef.current?.abort();
    setIsStreaming(false);
  }, []);

  return {
    streamChat,
    abortStream,
    isStreaming,
    streamContent,
    sources,
    toolCalls,
    activeTools,
    error,
  };
}
```

---

## 3. API Service Functions

### File: `src/services/api.ts`
```typescript
const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";
const API_V1 = `${API_BASE}/api/v1`;

// ── Auth ──────────────────────────────────────────────
export async function login(email: string, password: string) {
  const res = await fetch(`${API_V1}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) throw new Error((await res.json()).detail);
  return res.json();
}

// ── Chat History ───────────────────────────────────────
export async function fetchChatHistory(sessionId: string, token: string) {
  const res = await fetch(`${API_V1}/chat/history/${sessionId}`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error("Failed to fetch history");
  return res.json();
}

// ── Agent Info ─────────────────────────────────────────
export async function fetchAgentInfo(agentType: string) {
  const res = await fetch(`${API_V1}/agents/${agentType}/info`);
  return res.json();
}

// ── Suggestions ────────────────────────────────────────
export async function fetchSuggestions(agentType: string): Promise<string[]> {
  const res = await fetch(`${API_V1}/suggestions/${agentType}`);
  const data = await res.json();
  return data.suggestions || [];
}
```

---

## 4. Component Patterns

### Loading State trong Streaming
```tsx
// ✅ ĐÚNG — Hiển thị trạng thái tool đang chạy
function ToolIndicator({ activeTools }: { activeTools: string[] }) {
  if (activeTools.length === 0) return null;
  
  const toolLabels: Record<string, string> = {
    search_regulation: "🔍 Đang tìm quy chế...",
    search_scholarship: "🎓 Đang tìm học bổng...",
    search_bav_events_tool: "📅 Đang tìm sự kiện...",
    // Thêm tool mới vào đây
  };
  
  return (
    <div className="tool-indicator">
      {activeTools.map(tool => (
        <span key={tool}>{toolLabels[tool] || `⚙️ ${tool}...`}</span>
      ))}
    </div>
  );
}
```

### Sources Display
```tsx
function SourcesList({ sources }: { sources: Source[] }) {
  if (sources.length === 0) return null;
  
  return (
    <div className="sources">
      <h4>📍 Tham khảo</h4>
      <ul>
        {sources.map((src, i) => (
          <li key={i}>
            {src.url ? (
              <a href={src.url} target="_blank" rel="noopener noreferrer">
                {src.title}
              </a>
            ) : (
              <span>{src.title}</span>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}
```

---

## 5. Environment Variables

```bash
# .env.local (không commit)
VITE_API_URL=http://localhost:8000

# .env.production
VITE_API_URL=https://bavassistant.io.vn
```

```typescript
// Truy cập đúng cách trong code
const apiUrl = import.meta.env.VITE_API_URL;

// ❌ SAI — Hardcode URL
const apiUrl = "http://localhost:8000";
```

---

## 6. Chat History Format

```typescript
// Format chat_history khi gửi lên backend phải đúng:
const chatHistory: ChatMessage[] = [
  { role: "user", content: "Học bổng HVNH có những loại nào?" },
  { role: "assistant", content: "HVNH có các loại học bổng: ..." },
];

// Giới hạn: chỉ gửi 10 tin nhắn gần nhất để tránh token overflow
const trimmedHistory = chatHistory.slice(-10);

await fetch(endpoint, {
  body: JSON.stringify({
    query: currentMessage,
    chat_history: trimmedHistory,  // Đúng key name
  }),
});
```

---

## 7. Error Display Convention

```tsx
// ✅ ĐÚNG — User-friendly error messages tiếng Việt
const ERROR_MESSAGES: Record<string, string> = {
  "HTTP 401": "Phiên đăng nhập hết hạn, vui lòng đăng nhập lại",
  "HTTP 403": "Bạn không có quyền thực hiện hành động này",
  "HTTP 429": "Quá nhiều yêu cầu, vui lòng chờ vài giây",
  "HTTP 500": "Lỗi hệ thống, vui lòng thử lại sau",
  "Failed to fetch": "Không thể kết nối server, kiểm tra kết nối mạng",
};

function getErrorMessage(err: Error): string {
  for (const [key, msg] of Object.entries(ERROR_MESSAGES)) {
    if (err.message.includes(key)) return msg;
  }
  return "Đã xảy ra lỗi, vui lòng thử lại";
}
```
