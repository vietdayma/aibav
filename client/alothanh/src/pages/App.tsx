import React, { useState, useCallback } from "react";
import { ChatSession } from "../types";
import Header from "../components/Header";
import Sidebar from "../components/Sidebar";
import MainChat from "../components/MainChat";
import ChatHistoryModal from "../components/ChatHistoryModal";

// Helper function to generate valid UUID v4 even on non-secure http:// contexts
function generateUUID() {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
    const r = Math.random() * 16 | 0, v = c === 'x' ? r : ((r & 0x3) | 0x8);
    return v.toString(16);
  });
}

// Agent metadata for modal display
const AGENT_MAP: Record<string, { label: string; icon: string }> = {
  chatbot:     { label: "Hỏi đáp chung",          icon: "chat_bubble" },
  quydinh:     { label: "Quy định & Quy chế",     icon: "gavel" },
  hocbong:     { label: "Học bổng sinh viên",      icon: "school" },
  nghiencuu:   { label: "Nghiên cứu khoa học",     icon: "magnification_small" },
  tuyendung:   { label: "Tuyển dụng & Việc làm",   icon: "person_search" },
  sukien:      { label: "Sự kiện & Hội thảo",      icon: "event_upcoming" },
  it_study:    { label: "Hỗ trợ học tập",          icon: "terminal" },
  plagiarism:  { label: "Kiểm tra đạo văn",        icon: "balance" },
};

const App: React.FC = () => {
  const userIdStr = localStorage.getItem("auth_user_id");
  const userId = userIdStr && userIdStr !== "anonymous" ? userIdStr : undefined;
  const sessionStorageKey = `bav_chat_sessions_${userId || "anonymous"}`;

  const initialState = React.useMemo(() => {
    const saved = localStorage.getItem(sessionStorageKey);
    if (saved) {
      try {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed) && parsed.length > 0) {
          return { sessions: parsed as ChatSession[], agent: parsed[0].agent || "chatbot", sessionId: parsed[0].id };
        }
      } catch (e) {}
    }
    const id = generateUUID();
    return { sessions: [{ id, agent: "chatbot", title: "Đoạn chat mới" }] as ChatSession[], agent: "chatbot", sessionId: id };
  }, []);

  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [selectedAgent, setSelectedAgent] = useState(initialState.agent);
  const [sessions, setSessions] = useState<ChatSession[]>(initialState.sessions);
  const [selectedSessionId, setSelectedSessionId] = useState<string | null>(initialState.sessionId);


  // Chat History Modal state
  const [historyModalAgent, setHistoryModalAgent] = useState<string | null>(null);

  const startNewSession = useCallback((agent: string) => {
    const newId = generateUUID();
    const newSession: ChatSession = {
      id: newId,
      agent,
      title: "Đoạn chat mới",
    };
    setSessions((prev) => [newSession, ...prev]);
    setSelectedSessionId(newId);
    return newId;
  }, []);

  // When clicking an agent, start a new session for that agent
  const handleSelectAgent = useCallback((agent: string) => {
    setSelectedAgent(agent);
    startNewSession(agent);
  }, [startNewSession]);

  const updateSessionTitle = useCallback((sessionId: string, newTitle: string) => {
    setSessions((prev) =>
      prev.map((s) => (s.id === sessionId ? { ...s, title: newTitle } : s))
    );
  }, []);

  const handleSelectSession = useCallback((id: string) => {
    const session = sessions.find(s => s.id === id);
    if (session) {
      setSelectedAgent(session.agent);
      setSelectedSessionId(id);
    }
  }, [sessions]);

  const handleOpenHistory = useCallback((agentKey: string) => {
    setHistoryModalAgent(agentKey);
  }, []);

  // Try to load sessions from localStorage on mount (non-blocking, enhances with history)
  React.useEffect(() => {
    const loadSessions = async () => {
      let allSessions: ChatSession[] = [];

      // 1. Try Loading from DB
      try {
        const { getConversationList } = await import("../apis/chatApi");
        const dbSessions = await getConversationList(undefined, userId);

        if (dbSessions && dbSessions.length > 0) {
          allSessions = dbSessions.map((s: any) => ({
            id: s.id,
            agent: s.agent_code || "chatbot",
            title: s.title || "Đoạn chat"
          }));
        }
      } catch (e) {
        console.warn("Failed to load from DB:", e);
      }

      // 2. Load from localStorage as fallback
      if (allSessions.length === 0) {
        const saved = localStorage.getItem(sessionStorageKey);
        if (saved) {
          try {
            const parsed = JSON.parse(saved);
            if (Array.isArray(parsed) && parsed.length > 0) {
              allSessions = parsed;
            }
          } catch (e) {
            console.warn("Failed to parse local sessions:", e);
          }
        }
      }

      // 3. If we found saved sessions, replace the default one
      if (allSessions.length > 0) {
        setSessions(allSessions);
        setSelectedSessionId(allSessions[0].id);
        setSelectedAgent(allSessions[0].agent || "chatbot");
      }
      // If no sessions found, keep the default one created at init
    };

    loadSessions();
  }, []);

  // Save to localStorage when sessions change
  React.useEffect(() => {
    if (sessions.length > 0) {
      localStorage.setItem(sessionStorageKey, JSON.stringify(sessions));
    }
  }, [sessions]);

  const modalAgentInfo = historyModalAgent ? AGENT_MAP[historyModalAgent] : null;

  return (
    <div className="flex h-screen w-full bg-background-light dark:bg-background-dark text-slate-900 dark:text-slate-100 antialiased overflow-hidden">
      <Sidebar
        sidebarOpen={sidebarOpen}
        setSidebarOpen={setSidebarOpen}
        selectedAgent={selectedAgent}
        setSelectedAgent={handleSelectAgent}
        sessions={sessions}
        selectedSessionId={selectedSessionId}
        onSelectSession={handleSelectSession}
        onOpenHistory={handleOpenHistory}
      />
      <main className="flex-1 flex flex-col bg-background-light dark:bg-background-dark relative overflow-hidden">
        <Header />
        {selectedSessionId && (
          <MainChat
            key={selectedSessionId}
            agent={selectedAgent}
            sessionId={selectedSessionId}
            onUpdateTitle={(title) => updateSessionTitle(selectedSessionId, title)}
            onSelectAgent={handleSelectAgent}
          />
        )}
      </main>

      {/* Chat History Modal */}
      {historyModalAgent && modalAgentInfo && (
        <ChatHistoryModal
          isOpen={true}
          onClose={() => setHistoryModalAgent(null)}
          agentKey={historyModalAgent}
          agentLabel={modalAgentInfo.label}
          agentIcon={modalAgentInfo.icon}
          sessions={sessions}
          selectedSessionId={selectedSessionId}
          onSelectSession={handleSelectSession}
          onNewChat={() => handleSelectAgent(historyModalAgent)}
        />
      )}
    </div>
  );
};

export default App;
