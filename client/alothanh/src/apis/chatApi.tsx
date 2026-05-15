const BASE_URL = "/api/v1";

// Map frontend agent keys → correct server SSE streaming endpoints
const AGENT_ENDPOINT_MAP: Record<string, string> = {
  chatbot: `${BASE_URL}/agents/regulation/chat/stream`,
  quydinh: `${BASE_URL}/agents/regulation/chat/stream`,
  hocbong: `${BASE_URL}/agents/scholarship/chat/stream`,
  sukien: `${BASE_URL}/agents/event/chat/stream`,
  tailieu: `${BASE_URL}/agents/regulation/chat/stream`,
  nghiencuu: `${BASE_URL}/agents/research/research/chat/stream`,
  tuyendung: `${BASE_URL}/agents/job/evaluate/stream`,
  it_study: `${BASE_URL}/agents/it-study/chat/stream`,
  plagiarism: `${BASE_URL}/agents/plagiarism/chat/stream`,
};

const JOB_AGENT_KEYS = new Set(["tuyendung", "it_study", "plagiarism"]);
const FORM_AGENT_KEYS = new Set(["tuyendung", "it_study", "plagiarism", "sukien", "hocbong"]);

/**
 * Sends a user message to the correct agent endpoint via SSE.
 * Calls onToken for each streamed word, then onDone with sources.
 */
export async function streamUserMessage(
  agent: string,
  message: string,
  chatHistory: { role: string; content: string }[],
  onToken: (token: string) => void,
  onDone: (sources?: string[], toolCalls?: any[]) => void,
  onError: (err: string) => void,
  file?: File | null,
  onToolStatus?: (msg: string | null) => void
) {
  const url = AGENT_ENDPOINT_MAP[agent] ?? `${BASE_URL}/agents/regulation/chat/stream`;

  let fetchInit: RequestInit;

  if (FORM_AGENT_KEYS.has(agent)) {
    // Agents taking multipart/form-data
    const form = new FormData();
    form.append("query", message);
    form.append("chat_history", JSON.stringify(chatHistory));
    if (file && JOB_AGENT_KEYS.has(agent)) {
      const fileField = agent === "tuyendung" ? "cv_file" : "file";
      form.append(fileField, file);
    }
    fetchInit = {
      method: "POST",
      body: form,
      headers: { Accept: "text/event-stream" }
    };
  } else {
    // All other agents take JSON
    fetchInit = {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "text/event-stream" },
      body: JSON.stringify({ query: message, chat_history: chatHistory }),
    };
  }

  try {
    const res = await fetch(url, fetchInit);

    if (!res.ok || !res.body) {
      onError(`Lỗi kết nối server (HTTP ${res.status}). Đảm bảo server đang chạy tại localhost:8000.`);
      return;
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";
    const sources: string[] = [];
    const toolCalls: any[] = [];

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const parts = buffer.split("\n\n");
      buffer = parts.pop() ?? "";

      for (const part of parts) {
        const line = part.replace(/^data: /, "").trim();
        if (!line) continue;
        try {
          const event = JSON.parse(line);
          if (event.type === "token") {
            onToken(event.content ?? "");
          } else if (event.type === "tool_start") {
            const msg = event.friendly_message || `⏳ Đang xử lý: ${event.tool}...`;
            if (onToolStatus) onToolStatus(msg);
            toolCalls.push({ name: event.tool, args: event.args });
          } else if (event.type === "tool_end") {
            if (onToolStatus) onToolStatus(null);
          } else if (event.type === "sources" && Array.isArray(event.sources)) {
            sources.push(
              ...event.sources.map((s: { source?: string } | string) =>
                typeof s === "string" ? s : s?.source ?? ""
              )
            );
          } else if (event.type === "done") {
            onDone(sources, toolCalls);
          } else if (event.type === "error") {
            onError(event.message ?? "Lỗi không xác định từ server.");
          }
        } catch {
          // ignore malformed SSE lines
        }
      }
    }
    onDone(sources, toolCalls);
  } catch (err) {
    onError("Không thể kết nối đến máy chủ. Hãy chắc chắn server đang chạy tại localhost:8000.");
  }
}

/**
 * --- CHAT PERSISTENCE API ---
 */

export async function getConversationList(agentCode?: string, userId?: string) {
  const params = new URLSearchParams();
  if (agentCode) params.set("agent_code", agentCode);
  if (userId) params.set("user_id", userId);
  const qs = params.toString();
  const url = `${BASE_URL}/chats/${qs ? '?' + qs : ''}`;
  const res = await fetch(url);
  return res.ok ? await res.json() : [];
}


export async function getConversationDetail(id: string) {
  const res = await fetch(`${BASE_URL}/chats/${id}`);
  return res.ok ? await res.json() : null;
}

export async function createConversation(agentCode: string, title: string, id?: string, userId?: string) {
  const res = await fetch(`${BASE_URL}/chats/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ agent_code: agentCode, title, id, user_id: userId })
  });
  return res.ok ? await res.json() : null;
}

export async function updateConversationTitle(id: string, title: string) {
  const res = await fetch(`${BASE_URL}/chats/${id}?title=${encodeURIComponent(title)}`, {
    method: "PATCH"
  });
  return res.ok ? await res.json() : null;
}

export async function saveChatMessage(
  conversationId: string,
  role: string,
  content: string,
  toolCalls?: any[],
  context?: any[],
  tokensUsed?: number,
  latencyMs?: number,
  modelUsed?: string
) {
  const res = await fetch(`${BASE_URL}/chats/messages`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      conversation_id: conversationId,
      role,
      content,
      tool_calls: toolCalls,
      retrieved_context: context,
      tokens_used: tokensUsed,
      latency_ms: latencyMs,
      model_used: modelUsed,
    })
  });
  return res.ok ? await res.json() : null;
}

export async function getSuggestedQuestions(agent: string): Promise<string[]> {
  try {
    const res = await fetch(`${BASE_URL}/suggestions/${agent}`);
    if (!res.ok) return [];
    const data = await res.json();
    return data.suggestions || [];
  } catch (err) {
    console.error("Failed to fetch suggestions:", err);
    return [];
  }
}

/**
 * --- ADMIN API ---
 */

export async function getAdminUsers() {
  const res = await fetch(`${BASE_URL}/admin/users`);
  return res.ok ? await res.json() : [];
}

export async function getAdminRegistrations() {
  const res = await fetch(`${BASE_URL}/admin/registrations`);
  return res.ok ? await res.json() : [];
}

