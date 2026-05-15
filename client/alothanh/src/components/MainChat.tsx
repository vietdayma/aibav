import React, { useState, useEffect, useRef } from "react";
import ChatInput from "./ChatInput";
import { streamUserMessage, getSuggestedQuestions } from "../apis/chatApi";
import RecruitmentPanel from "./RecruitmentPanel";
import JobApplicationWorkspace from "./JobApplicationWorkspace";
import JobApplicationDashboard from "./JobApplicationDashboard";
import AgentNavigationCards from "./AgentNavigationCards";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import adminApi from "../apis/adminApi";

interface Message {
  id: number;
  sender: "user" | "bot";
  text: string;
  streaming?: boolean;
  toolStatus?: string | null;
  sources?: string[];
  toolCalls?: any[];
  feedback?: "up" | "down";
}

interface MainChatProps {
  agent: string;
  sessionId: string;
  onUpdateTitle?: (title: string) => void;
  onSelectAgent?: (agentKey: string) => void;
}

const getBotGreeting = (agent: string) => {
  const base = "Xin chào! Tôi là trợ lý AI của Học viện Ngân hàng.\n\n";
  switch (agent) {
    case "tuyendung":
      return base + "Tôi là chuyên gia **Tư vấn Tuyển dụng & Việc làm**. Sẵn sàng đồng hành cùng bạn trên con đường phát triển sự nghiệp!\n\n" +
        "Tôi có thể hỗ trợ bạn:\n" +
        "- ✨ Tìm kiếm các cơ hội việc làm và thực tập mới nhất tại các ngân hàng.\n" +
        "- ✨ Chấm điểm và nhận xét CV của bạn dựa trên yêu cầu thực tế (JD).\n" +
        "- ✨ Tư vấn lộ trình thăng tiến và kỹ năng phỏng vấn chuyên nghiệp.\n\n" +
        "Bạn muốn tôi phân tích CV hay tìm việc giúp bạn ngay hôm nay?";
    case "nghiencuu":
      return base + "Tôi là chuyên gia **Hỗ trợ Nghiên cứu Khoa học**. Rất vui được đồng hành cùng bạn khám phá tri thức!\n\n" +
        "Tôi có thể hỗ trợ bạn:\n" +
        "- 📖 Tra cứu nhanh các quy định, biểu mẫu và tạp chí khoa học của HVNH.\n" +
        "- 📖 Hướng dẫn cách thức trình bày và viết một đề cương NCKH đạt chuẩn.\n" +
        "- 📖 Tóm tắt các văn bản nghiên cứu dài một cách dễ hiểu nhất.\n\n" +
        "Bạn đang cần tìm tài liệu gì hay muốn tôi hướng dẫn cách làm NCKH?";
    case "hocbong":
      return base + "Tôi là chuyên gia **Tư vấn Học bổng sinh viên**. Chào mừng bạn!\n\n" +
        "Tôi có thể hỗ trợ bạn:\n" +
        "- 🎓 Cập nhật các thông tin học bổng Khuyến khích học tập và học bổng tài trợ mới nhất.\n" +
        "- 🎓 Giải đáp chi tiết về điều kiện, tiêu chí và thủ tục nộp hồ sơ.\n" +
        "- 🎓 Hướng dẫn sinh viên có hoàn cảnh khó khăn tiếp cận các nguồn hỗ trợ.\n\n" +
        "Bạn đang quan tâm đến loại học bổng nào?";
    case "sukien":
      return base + "Tôi là chuyên gia **Thông tin Sự kiện & Hội thảo**. Rất vui được gặp bạn!\n\n" +
        "Tôi có thể hỗ trợ bạn:\n" +
        "- 🎉 Cập nhật lịch trình các hội thảo, cuộc thi và tọa đàm sắp diễn ra tại trường.\n" +
        "- 🎉 Cung cấp thông tin chi tiết để bạn đăng ký tham gia các hoạt động ngoại khóa.\n" +
        "- 🎉 Theo dõi các phong trào Đoàn - Hội và các CLB sinh viên.\n\n" +
        "Bạn muốn tìm sự kiện nào để tham gia trong tuần này?";
    case "it_study":
      return base + "Tôi là **IT Study Mentor**, người bạn đồng hành của sinh viên Khoa CNTT!\n\n" +
        "Tôi có thể hỗ trợ bạn:\n" +
        "- 💻 Giải thích cặn kẽ các thuật toán, cấu trúc dữ liệu và kiến thức lập trình.\n" +
        "- 💻 Hỗ trợ tìm lỗi (debug) và tối ưu hóa các đoạn code phức tạp.\n" +
        "- 💻 Hướng dẫn triển khai dự án thực tế (React, FastAPI, Database...).\n\n" +
        "Hôm nay bạn đang gặp khó khăn ở môn học hay đoạn code nào? Hãy gửi cho tôi nhé!";
    case "plagiarism":
      return base + "Tôi là chuyên gia **Kiểm soát Đạo văn & Trích dẫn**. Sẵn sàng hỗ trợ bạn hoàn thiện đồ án!\n\n" +
        "Tôi có thể hỗ trợ bạn:\n" +
        "- 🔍 Quét và kiểm tra tỷ lệ trùng lặp của văn bản hoặc mã nguồn.\n" +
        "- 🔍 Chỉ ra chính xác các nguồn đã bị sao chép.\n" +
        "- 🔍 Hướng dẫn cách viết lại câu (paraphrase) và trích dẫn chuẩn APA.\n\n" +
        "Vui lòng gửi cho tôi đoạn văn hoặc upload file tài liệu bạn cần kiểm tra.";
    case "quydinh":
      return base + "Tôi là chuyên gia **Quy định & Quy chế HVNH**. Rất vui được hỗ trợ bạn!\n\n" +
        "Tôi có thể hỗ trợ bạn:\n" +
        "- 📜 Giải đáp mọi thắc mắc về quy chế đào tạo, điểm rèn luyện, chuẩn đầu ra.\n" +
        "- 📜 Hướng dẫn chi tiết thủ tục hành chính, xin cấp giấy xác nhận.\n" +
        "- 📜 Cập nhật các quy định mới nhất về học phí, thi cử và xét tốt nghiệp.\n\n" +
        "Bạn đang vướng mắc ở quy trình thủ tục nào?";
    case "chatbot":
    default:
      return "👋 Xin chào! Tôi là **BAV Assistant** — trợ lý AI trung tâm của Học viện Ngân hàng.\n\n" +
        "Tôi đóng vai trò **điều hướng thông minh**: lắng nghe câu hỏi của bạn và kết nối với đúng chuyên gia AI phù hợp nhất.\n\n" +
        "Bạn có thể:\n" +
        "- **Nhập câu hỏi** ngay bên dưới — tôi sẽ tự phân tích và chuyển đến đúng agent.\n" +
        "- **Bấm trực tiếp** vào chuyên gia mong muốn bên dưới để bắt đầu ngay.\n\n" +
        "Hôm nay bạn cần hỗ trợ gì?";
  }
};

const AGENT_LABELS: { [key: string]: string } = {
  chatbot: "Hỏi đáp chung",
  tailieu: "Tài liệu học thuật",
  tuyendung: "Tuyển dụng & Việc làm",
  sukien: "Sự kiện & Hội thảo",
  hocbong: "Học bổng sinh viên",
  nghiencuu: "Nghiên cứu khoa học",
  quydinh: "Quy định & Quy chế",
  it_study: "Hỗ trợ học tập",
  plagiarism: "Kiểm tra đạo văn",
};

const MainChat: React.FC<MainChatProps> = ({ agent, sessionId, onUpdateTitle, onSelectAgent }) => {
  const userId = localStorage.getItem("auth_user_id") || undefined;
  const [allMessages, setAllMessages] = useState<{ [sid: string]: Message[] }>({});
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const isStreaming = useRef(false);

  const messages = allMessages[sessionId] ?? [
    { id: 1, sender: "bot", text: getBotGreeting(agent) },
  ];

  // Workspace State
  const [workspaceOpen, setWorkspaceOpen] = useState(false);
  const [workspaceData, setWorkspaceData] = useState({
    title: "",
    company: "",
    matchScore: 0,
    jdSummary: "",
    hrEmail: "",
    suggestedLetter: "",
  });
  const [lastCvFile, setLastCvFile] = useState<File | null>(null);

  // Init session with greeting and fetch suggestions
  useEffect(() => {
    const loadMessages = async () => {
      // 1. Try loading from DB first
      try {
        const { getConversationDetail } = await import("../apis/chatApi");
        const detail = await getConversationDetail(sessionId);
        if (detail && detail.messages && detail.messages.length > 0) {
          const dbMsgs = detail.messages.map((m: any, idx: number) => ({
            id: idx + 1,
            sender: m.role === "assistant" || m.role === "bot" ? "bot" : "user",
            text: m.content,
            sources: m.retrieved_context || [],
            toolCalls: m.tool_calls || []
          }));
          if (dbMsgs.length > 0 && dbMsgs[0].sender === "user") {
            dbMsgs.unshift({ id: 0, sender: "bot", text: getBotGreeting(agent) });
            dbMsgs.forEach((m: any, idx: number) => m.id = idx + 1);
          }
          setAllMessages((prev) => ({ ...prev, [sessionId]: dbMsgs }));
        } else {
          // Fallback to localStorage if DB empty or failed
          const saved = localStorage.getItem("bav_chat_messages");
          if (saved) {
            try {
              const parsed = JSON.parse(saved);
              if (parsed[sessionId]) {
                setAllMessages(parsed);
              } else {
                setAllMessages((prev) => ({
                  ...prev,
                  [sessionId]: [{ id: 1, sender: "bot", text: getBotGreeting(agent) }],
                }));
              }
            } catch (e) {
              console.error("Failed to parse local messages", e);
            }
          } else {
            setAllMessages((prev) => ({
              ...prev,
              [sessionId]: [{ id: 1, sender: "bot", text: getBotGreeting(agent) }],
            }));
          }
        }
            } catch (e) {
        console.error("Failed to load from DB", e);
        // FIX: Fallback to localStorage when DB fails
        const saved = localStorage.getItem("bav_chat_messages");
        if (saved) {
          try {
            const parsed = JSON.parse(saved);
            if (parsed[sessionId]) {
              setAllMessages(parsed);
              return;
            }
          } catch (parseErr) {
            console.error("Failed to parse local messages", parseErr);
          }
        }
        setAllMessages((prev) => ({
          ...prev,
          [sessionId]: [{ id: 1, sender: "bot", text: getBotGreeting(agent) }],
        }));
      }

    };

    loadMessages();
    getSuggestedQuestions(agent).then(setSuggestions);
    // Load workspace data from localStorage
    const savedWorkspace = localStorage.getItem("bav_workspace_data");
    if (savedWorkspace) {
      try {
        setWorkspaceData(JSON.parse(savedWorkspace));
      } catch (e) {
        console.error("Failed to parse workspace data", e);
      }
    }
  }, [sessionId, agent]);

  // Save to localStorage when workspaceData changes
  useEffect(() => {
    if (workspaceData.title) {
      localStorage.setItem("bav_workspace_data", JSON.stringify(workspaceData));
    }
  }, [workspaceData]);

  // Save to localStorage when allMessages changes
    // Save to localStorage when allMessages changes — MERGE instead of overwrite
  useEffect(() => {
    if (Object.keys(allMessages).length > 0) {
      try {
        const existing = localStorage.getItem("bav_chat_messages");
        const merged = existing ? { ...JSON.parse(existing), ...allMessages } : allMessages;
        localStorage.setItem("bav_chat_messages", JSON.stringify(merged));
      } catch (e) {
        localStorage.setItem("bav_chat_messages", JSON.stringify(allMessages));
      }
    }
  }, [allMessages]);


  // Auto-scroll
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  // Build chat_history for the API from current session messages
  const buildHistory = (msgs: Message[]) =>
    msgs
      .filter((m) => !m.streaming)
      .map((m) => ({ role: m.sender === "user" ? "user" : "assistant", content: m.text }));

  const sendMessage = async (text: string, file?: File | null) => {
    if (isStreaming.current) return;
    isStreaming.current = true;
    if (file) setLastCvFile(file);

    const currentMsgs = allMessages[sessionId] ?? [
      { id: 1, sender: "bot", text: getBotGreeting(agent) },
    ];

    const userMsg: Message = {
      id: currentMsgs.length + 1,
      sender: "user",
      text: file ? `${text}\n*(Đính kèm tệp: ${file.name})*` : text,
    };

    const botPlaceholder: Message = {
      id: currentMsgs.length + 2,
      sender: "bot",
      text: "",
      streaming: true,
    };

    const withUser = [...currentMsgs, userMsg, botPlaceholder];
    setAllMessages((prev) => ({ ...prev, [sessionId]: withUser }));

    // Auto-update session title and save to DB if it's the first user message
    const userMsgCount = currentMsgs.filter(m => m.sender === "user").length;
    if (userMsgCount === 0) {
      const topic = text.length > 30 ? text.substring(0, 30) + "..." : text;

      // Update local state via App.tsx prop
      if (onUpdateTitle) onUpdateTitle(topic);

      import("../apis/chatApi").then(api => {
        // 1. Create conversation in DB with the frontend sessionId (UUID) + user_id
        api.createConversation(agent, topic, sessionId, userId).then((conv) => {
          if (conv && conv.id) {
            // Success creating conv, now save the user message
            api.saveChatMessage(conv.id, "user", userMsg.text).catch(err => console.error("DB User Msg save failed:", err));
          }
        }).catch(err => console.error("DB Create Conv failed:", err));
      });
    } else {
      // Just save message to DB
      import("../apis/chatApi").then(api => {
        api.saveChatMessage(sessionId, "user", userMsg.text).catch(err => console.error("DB User Message save failed:", err));
      });
    }

    const streamStartTime = Date.now(); // đo latency

    await streamUserMessage(
      agent,
      text,
      buildHistory(currentMsgs),
      // onToken — append each streamed word
      // onToken — batch tokens via requestAnimationFrame for smooth rendering
(() => {
  let tokenBuffer = "";
  let rafId: number | null = null;
  const flushTokens = () => {
    if (!tokenBuffer) return;
    const batch = tokenBuffer;
    tokenBuffer = "";
    rafId = null;
    setAllMessages((prev) => {
      const msgs = [...(prev[sessionId] ?? [])];
      const last = msgs[msgs.length - 1];
      if (last?.streaming) {
        msgs[msgs.length - 1] = { ...last, text: last.text + batch };
      }
      return { ...prev, [sessionId]: msgs };
    });
  };
  return (token: string) => {
    tokenBuffer += token;
    if (!rafId) {
      rafId = requestAnimationFrame(flushTokens);
    }
  };
})(),

      (sources, toolCalls) => {
        setAllMessages((prev) => {
          const msgs = [...(prev[sessionId] ?? [])];
          const last = msgs[msgs.length - 1];
          if (last?.streaming) {
            msgs[msgs.length - 1] = { ...last, streaming: false, sources, toolCalls };

            // RELIABLE WORKSPACE SYNC: Parse <job_metadata> tag
            const metadataMatch = last.text.match(/<job_metadata>([\s\S]*?)<\/job_metadata>/);
            if (metadataMatch) {
              try {
                let jsonStr = metadataMatch[1].trim();
                jsonStr = jsonStr.replace(/^```json\s*|```$/g, "").trim();
                const data = JSON.parse(jsonStr);
                setWorkspaceData({
                  title: data.title || data.position || "Vị trí ứng tuyển",
                  company: data.company || "Công ty",
                  matchScore: data.match_score || data.matchScore || 0,
                  jdSummary: data.jd_summary || data.jdSummary || "Phân tích JD chi tiết...",
                  hrEmail: data.hr_email || data.hrEmail || "",
                  suggestedLetter: data.suggested_letter || data.suggestedLetter || "",
                });
              } catch (e) {
                console.error("Failed to parse job metadata", e);
              }
            } else {
              // Fallback to legacy heuristic
              const emailMatch = last.text.match(/([a-zA-Z0-9._-]+@[a-zA-Z0-9._-]+\.[a-zA-Z0-9_-]+)/);
              const scoreMatch = last.text.match(/(\d+)\/100/);
              if (emailMatch) {
                setWorkspaceData(prevWS => ({
                  ...prevWS,
                  hrEmail: emailMatch[0],
                  matchScore: scoreMatch ? parseInt(scoreMatch[1]) : prevWS.matchScore || 85
                }));
              }
            }

            // Save final bot response to DB with latency & token metrics
            import("../apis/chatApi").then(api => {
              const latencyMs = Date.now() - streamStartTime;
              // ước lượng token: GPT-4o-mini ≈ 1 token / 4 ky tự (tiếng Anh) hoặc / 2 ky tự (tiếng Việt)
              const textLen = (userMsg.text + last.text).length;
              const estimatedTokens = Math.ceil(textLen / 3);
              api.saveChatMessage(
                sessionId, "assistant", last.text,
                toolCalls, sources,
                estimatedTokens, latencyMs, "gpt-4o-mini"
              ).catch(err => console.error("DB Bot save failed:", err));
            });

          }
          return { ...prev, [sessionId]: msgs };
        });
        isStreaming.current = false;
      },
      // onError
      (err) => {
        setAllMessages((prev) => {
          const msgs = [...(prev[sessionId] ?? [])];
          const last = msgs[msgs.length - 1];
          if (last?.streaming) {
            msgs[msgs.length - 1] = {
              ...last,
              text: `⚠️ ${err}`,
              streaming: false,
            };
          }
          return { ...prev, [sessionId]: msgs };
        });
        isStreaming.current = false;
      },
      file,
      // onToolStatus
      (status) => {
        setAllMessages((prev) => {
          const msgs = [...(prev[sessionId] ?? [])];
          const last = msgs[msgs.length - 1];
          if (last?.streaming) {
            msgs[msgs.length - 1] = { ...last, toolStatus: status };
          }
          return { ...prev, [sessionId]: msgs };
        });
      }
    );
  };

  return (
    <div className="flex flex-1 min-h-0 w-full relative">
      <div className="flex flex-col flex-1 min-h-0 bg-background-light dark:bg-background-dark">
        {/* Messages area */}
        <div className="flex-1 min-h-0 overflow-y-auto px-4 md:px-12 py-8 space-y-8 custom-scrollbar">
          {/* Agent info bar */}
          <div className="flex items-center justify-between bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-4 py-2.5 shadow-sm">
            <div className="flex items-center gap-2">
              <span className="material-symbols-outlined text-primary text-lg">description</span>
              <span className="text-sm font-medium text-slate-700 dark:text-slate-300">
                {AGENT_LABELS[agent] || agent}
              </span>
            </div>

            {/* INTEGRATION: WORKSPACE TOGGLE */}
            {agent === "tuyendung" && (
              <div className="flex bg-slate-100 dark:bg-slate-900/50 p-1 rounded-xl border border-slate-200 dark:border-slate-800">
                <button
                  onClick={() => setWorkspaceOpen(false)}
                  className={`px-4 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-2 ${!workspaceOpen ? 'bg-white dark:bg-slate-800 shadow-sm text-primary' : 'text-slate-500 hover:text-slate-700'}`}
                >
                  <span className="material-symbols-outlined text-[16px]">forum</span>
                  Hội thoại
                </button>
                <button
                  onClick={() => setWorkspaceOpen(true)}
                  className={`px-4 py-1.5 rounded-lg text-xs font-bold transition-all flex items-center gap-2 ${workspaceOpen ? 'bg-white dark:bg-slate-800 shadow-sm text-primary' : 'text-slate-500 hover:text-slate-700'}`}
                >
                  <span className="material-symbols-outlined text-[16px]">rocket_launch</span>
                  Workspace
                </button>
              </div>
            )}
          </div>

          {!workspaceOpen ? (
            <>
              {messages.map((msg) => {
                if (msg.sender === "bot") {
                  return (
                    <div key={msg.id} className="flex items-start gap-4 max-w-4xl group">
                      <div className="size-10 rounded-full bg-primary/10 flex items-center justify-center shrink-0 border border-primary/20">
                        <span className="material-symbols-outlined text-primary">smart_toy</span>
                      </div>
                      <div className="flex flex-col gap-1 flex-1">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-bold text-slate-500 uppercase">BAV Assistant</span>
                        </div>
                        <div className="bg-white dark:bg-slate-800 p-4 rounded-2xl rounded-tl-none shadow-sm border border-slate-100 dark:border-slate-700 text-slate-800 dark:text-slate-200 leading-relaxed w-fit flex flex-col gap-2 min-w-[60px]">
                          {msg.text || !msg.streaming ? (
                            <div className="markdown-body text-[14.5px]">
                              <ReactMarkdown
                                remarkPlugins={[remarkGfm]}
                                components={{
                                  a: ({ node, ...props }) => (
                                    <a {...props} target="_blank" rel="noopener noreferrer" />
                                  )
                                }}
                              >
                                {msg.text.replace(/<job_metadata>[\s\S]*?<\/job_metadata>/, "").replace(/=====WIDGET_DATA=====\n[\s\S]*?\n==================/g, "").trim() + (msg.streaming ? " █" : "")}
                              </ReactMarkdown>
                            </div>
                          ) : (
                            <div className="flex gap-1.5 items-center justify-center h-5 px-1">
                              <span className="size-1.5 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: "0ms" }} />
                              <span className="size-1.5 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: "150ms" }} />
                              <span className="size-1.5 rounded-full bg-slate-400 animate-bounce" style={{ animationDelay: "300ms" }} />
                            </div>
                          )}

                          {msg.toolStatus && (
                            <div className="mt-2 text-[13px] text-slate-500 italic bg-slate-50 dark:bg-slate-900/50 p-2 rounded-lg border border-slate-100 dark:border-slate-800 flex items-center gap-2">
                              {msg.toolStatus}
                            </div>
                          )}

                          {/* --- BEGIN WIDGET PARSER --- */}
                          {!msg.streaming && msg.text.includes("=====WIDGET_DATA=====") && (
                            <div className="mt-4 p-4 border border-blue-200 bg-blue-50 dark:bg-slate-800/80 rounded-xl">
                              {(() => {
                                try {
                                  const jsonMatch = msg.text.match(/=====WIDGET_DATA=====\n([\s\S]*?)\n==================/);
                                  if (jsonMatch) {
                                    const widgetData = JSON.parse(jsonMatch[1]);

                                    // ===== WIDGET: HỌC BỔNG =====
                                    if (widgetData.action === "scholarship_apply") {
                                      return (
                                        <div className="space-y-3">
                                          <h3 className="font-bold text-blue-700 dark:text-blue-300 flex items-center gap-2">
                                            <span className="material-symbols-outlined">school</span>
                                            Đăng ký hồ sơ: {widgetData.scholarship_name}
                                          </h3>
                                          <p className="text-sm text-slate-600 dark:text-slate-400">Vui lòng điền các thông tin dưới đây để gửi đi đánh giá sơ bộ.</p>
                                          <div className="grid gap-3 mt-2">
                                            {widgetData.fields.map((field: string, idx: number) => (
                                              <div key={idx}>
                                                <label className="text-xs font-semibold text-slate-600 dark:text-slate-400 block mb-1">{field}</label>
                                                <input 
                                                  id={`scholarship-${idx}-${msg.id}`}
                                                  type="text" 
                                                  className="w-full text-sm p-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700" 
                                                  placeholder={`Nhập ${field.toLowerCase()}...`} 
                                                />
                                              </div>
                                            ))}
                                          </div>
                                          <button
                                            className="w-full mt-2 py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-bold flex items-center justify-center gap-2 transition-colors"
                                            onClick={async (e) => {
                                              const btn = e.currentTarget;
                                              const originalText = btn.innerHTML;
                                              try {
                                                btn.disabled = true;
                                                btn.innerHTML = '<span class="material-symbols-outlined animate-spin text-[18px]">sync</span> Đang gửi hồ sơ...';
                                                
                                                const payload = {
                                                  scholarship_id: widgetData.scholarship_id || "internal_id",
                                                  scholarship_title: widgetData.scholarship_name,
                                                  full_name: (document.getElementById(`scholarship-0-${msg.id}`) as HTMLInputElement)?.value,
                                                  student_id: (document.getElementById(`scholarship-1-${msg.id}`) as HTMLInputElement)?.value,
                                                  email: (document.getElementById(`scholarship-2-${msg.id}`) as HTMLInputElement)?.value,
                                                  phone: (document.getElementById(`scholarship-3-${msg.id}`) as HTMLInputElement)?.value,
                                                  gpa: parseFloat((document.getElementById(`scholarship-4-${msg.id}`) as HTMLInputElement)?.value || "0"),
                                                  reason: (document.getElementById(`scholarship-5-${msg.id}`) as HTMLInputElement)?.value,
                                                };

                                                await adminApi.applyScholarship(payload);
                                                
                                                btn.innerHTML = '<span class="material-symbols-outlined text-[18px]">check_circle</span> Nộp thành công!';
                                                btn.classList.replace("bg-blue-600", "bg-green-600");
                                                btn.classList.replace("hover:bg-blue-700", "hover:bg-green-700");
                                                sendMessage(`Tôi đã nộp đơn đăng ký học bổng: ${widgetData.scholarship_name} thành công.`);
                                              } catch (err: any) {
                                                console.error(err);
                                                btn.disabled = false;
                                                btn.innerHTML = originalText;
                                                alert("Có lỗi xảy ra: " + err.message);
                                              }
                                            }}
                                          >
                                            <span className="material-symbols-outlined text-[18px]">send</span>
                                            Nộp hồ sơ ngay
                                          </button>
                                        </div>
                                      );
                                    }

                                      // ===== WIDGET: ĐĂNG KÝ SỰ KIỆN (REDESIGN) =====
                                      if (widgetData.action === 'event_register') {
                                        const isExternal = widgetData.is_external === true;
                                        return (
                                          <div className='space-y-4 animate-in fade-in slide-in-from-bottom-2 duration-300'>
                                            {/* Event Info Card */}
                                            <div className={`rounded-xl overflow-hidden border shadow-sm ${isExternal ? 'bg-purple-50 dark:bg-purple-900/10 border-purple-200 dark:border-purple-800/50' : 'bg-indigo-50 dark:bg-indigo-900/10 border-indigo-200 dark:border-indigo-800/50'}`}>
                                              {/* Event Banner Image from MinIO */}
                                              {widgetData.image_url && (
                                                <div className='relative h-32 w-full overflow-hidden bg-slate-200 dark:bg-slate-800'>
                                                  <img 
                                                    src={widgetData.image_url} 
                                                    alt={widgetData.event_name}
                                                    className='w-full h-full object-cover transition-transform duration-500 hover:scale-105'
                                                    onError={(e) => {
                                                      (e.target as any).style.display = 'none';
                                                    }}
                                                  />
                                                  <div className='absolute inset-0 bg-gradient-to-t from-black/40 to-transparent pointer-events-none' />
                                                </div>
                                              )}

                                              <div className='p-4'>
                                                <div className='flex items-start gap-3'>
                                                  <span className={`material-symbols-outlined text-2xl mt-0.5 ${isExternal ? 'text-purple-600 dark:text-purple-400' : 'text-indigo-600 dark:text-indigo-400'}`}>
                                                    {isExternal ? 'public' : 'account_balance'}
                                                  </span>
                                                  <div className='flex-1 min-w-0'>
                                                    <div className='flex items-center gap-2 flex-wrap'>
                                                      <span className={`text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full ${isExternal ? 'bg-purple-200 dark:bg-purple-800 text-purple-800 dark:text-purple-200' : 'bg-indigo-200 dark:bg-indigo-800 text-indigo-800 dark:text-indigo-200'}`}>
                                                        {isExternal ? '🌐 Sự kiện Quốc tế / Bên ngoài' : '🏛️ Sự kiện Nội bộ HVNH'}
                                                      </span>
                                                      {widgetData.event_type && (
                                                        <span className='text-[10px] text-slate-500 dark:text-slate-400 font-medium'>{widgetData.event_type}</span>
                                                      )}
                                                    </div>
                                                    <h3 className={`font-bold text-base mt-2 leading-tight ${isExternal ? 'text-purple-800 dark:text-purple-200' : 'text-indigo-800 dark:text-indigo-200'}`}>
                                                      {widgetData.event_name}
                                                    </h3>
                                                    <div className='mt-2 grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-slate-600 dark:text-slate-400'>
                                                      {widgetData.event_date && (
                                                        <div className='flex items-center gap-1'>
                                                          <span className='material-symbols-outlined text-[14px]'>calendar_today</span>
                                                          <span>{widgetData.event_date}</span>
                                                        </div>
                                                      )}
                                                      {widgetData.registration_deadline && (
                                                        <div className='flex items-center gap-1 text-red-600 dark:text-red-400 font-medium'>
                                                          <span className='material-symbols-outlined text-[14px]'>timer</span>
                                                          <span>HĐK: {widgetData.registration_deadline}</span>
                                                        </div>
                                                      )}
                                                      {widgetData.ticket_price && (
                                                        <div className='flex items-center gap-1'>
                                                          <span className='material-symbols-outlined text-[14px]'>payments</span>
                                                          <span>{widgetData.ticket_price}</span>
                                                        </div>
                                                      )}
                                                      {widgetData.rl_points && widgetData.rl_points !== '0' && (
                                                        <div className='flex items-center gap-1 text-green-600 dark:text-green-400 font-bold'>
                                                          <span className='material-symbols-outlined text-[14px]'>star</span>
                                                          <span>+{widgetData.rl_points} điểm rèn luyện</span>
                                                        </div>
                                                      )}
                                                    </div>
                                                    {widgetData.location && (
                                                      <div className='mt-2 flex items-start gap-1 text-xs text-slate-500 dark:text-slate-400'>
                                                        <span className='material-symbols-outlined text-[14px] mt-0.5 shrink-0'>location_on</span>
                                                        <span className='line-clamp-2'>{widgetData.location}</span>
                                                      </div>
                                                    )}
                                                  </div>
                                                </div>
                                              </div>
                                            </div>

                                            {/* NHÁNH: SỰ KIỆN BÊN NGOÀI */}
                                            {isExternal ? (
                                              <div className='space-y-3'>
                                                <div className='bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-700 rounded-lg p-3 text-sm text-amber-800 dark:text-amber-200'>
                                                  <div className='flex items-start gap-2'>
                                                    <span className='material-symbols-outlined text-[18px] shrink-0 mt-0.5'>info</span>
                                                    <p>Đây là sự kiện bên ngoài HVNH. Để đăng ký chính thức, bạn cần truy cập trang web của ban tổ chức. Hệ thống BAV sẽ lưu thông tin quan tâm của bạn.</p>
                                                  </div>
                                                </div>

                                                <div className='grid grid-cols-2 gap-3'>
                                                  <div>
                                                    <label className='text-xs font-semibold text-slate-600 dark:text-slate-400 block mb-1'>Họ và tên</label>
                                                    <input id={`ext-name-${widgetData.event_id}`} type='text' className='w-full text-sm p-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700' placeholder='Nguyễn Văn A...' />
                                                  </div>
                                                  <div>
                                                    <label className='text-xs font-semibold text-slate-600 dark:text-slate-400 block mb-1'>Mã sinh viên</label>
                                                    <input id={`ext-msv-${widgetData.event_id}`} type='text' className='w-full text-sm p-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700' placeholder='21A12345' />
                                                  </div>
                                                </div>

                                                <div className='flex gap-2'>
                                                  {widgetData.registration_url && (
                                                    <a
                                                      href={widgetData.registration_url}
                                                      target='_blank'
                                                      rel='noopener noreferrer'
                                                      className='flex-1 py-2.5 bg-purple-600 hover:bg-purple-700 text-white rounded-lg text-sm font-bold flex items-center justify-center gap-2 transition-colors text-center'
                                                      onClick={() => sendMessage(`Tôi đang truy cập trang đăng ký chính thức của "${widgetData.event_name}".`)}
                                                    >
                                                      <span className='material-symbols-outlined text-[18px]'>open_in_new</span>
                                                      Đăng ký chính thức
                                                    </a>
                                                  )}
                                                  <button
                                                    className='flex-1 py-2.5 bg-slate-200 hover:bg-slate-300 dark:bg-slate-700 dark:hover:bg-slate-600 text-slate-700 dark:text-slate-200 rounded-lg text-sm font-bold flex items-center justify-center gap-2 transition-colors'
                                                    onClick={(e) => {
                                                      const btn = e.currentTarget;
                                                      btn.innerHTML = '<span class="material-symbols-outlined text-[18px]">bookmark_added</span> Đã lưu!';
                                                      sendMessage(`Tôi muốn theo dõi sự kiện "${widgetData.event_name}" và nhắc nhở khi đến hạn đăng ký.`);
                                                    }}
                                                  >
                                                    <span className='material-symbols-outlined text-[18px]'>bookmark_add</span>
                                                    Lưu & Theo dõi
                                                  </button>
                                                </div>
                                              </div>
                                            ) : (
                                              /* NHÁNH: SỰ KIỆN NỘI BỘ HVNH */
                                              <div className='space-y-3'>
                                                <p className='text-sm text-slate-600 dark:text-slate-400 text-center font-medium'>✨ Điền thông tin để xác nhận chỗ ngồi của bạn.</p>
                                                <div className='grid gap-3'>
                                                  {widgetData.fields.map((field: string, idx: number) => (
                                                    <div key={idx} className='space-y-1'>
                                                      <label className='text-[11px] font-bold text-slate-500 dark:text-slate-400 uppercase tracking-tight ml-1'>{field}</label>
                                                      <input 
                                                        id={`event-reg-${idx}-${msg.id}`}
                                                        type='text' 
                                                        className='w-full text-sm p-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-sm focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition-all outline-none' 
                                                        placeholder={`Điền ${field.toLowerCase()}...`} 
                                                      />
                                                    </div>
                                                  ))}
                                                </div>
                                                <button
                                                  className='w-full py-3 bg-gradient-to-r from-indigo-600 to-indigo-700 hover:from-indigo-700 hover:to-indigo-800 text-white rounded-xl text-sm font-bold flex items-center justify-center gap-2 shadow-md shadow-indigo-200 dark:shadow-none transition-all active:scale-[0.98]'
                                                  onClick={async (e) => {
                                                    const btn = e.currentTarget;
                                                    const originalHTML = btn.innerHTML;
                                                    btn.innerHTML = '<span class="material-symbols-outlined animate-spin text-[18px]">sync</span> Đang gửi...';
                                                    btn.disabled = true;
                                                    const body = {
                                                      event_id: widgetData.event_id,
                                                      event_name: widgetData.event_name,
                                                      ho_va_ten: (document.getElementById(`event-reg-0-${msg.id}`) as HTMLInputElement)?.value || '',
                                                      ma_sinh_vien: (document.getElementById(`event-reg-1-${msg.id}`) as HTMLInputElement)?.value || '',
                                                      so_dien_thoai: (document.getElementById(`event-reg-2-${msg.id}`) as HTMLInputElement)?.value || '',
                                                      email: (document.getElementById(`event-reg-3-${msg.id}`) as HTMLInputElement)?.value || '',
                                                      lop_khoa_hoc: (document.getElementById(`event-reg-4-${msg.id}`) as HTMLInputElement)?.value || '',
                                                    };
                                                    console.log('[EventReg] msg.id=', msg.id, 'body=', JSON.stringify(body));
                                                    if (!body.ho_va_ten || !body.ma_sinh_vien) {
                                                      alert('Vui lòng điền đầy đủ Họ tên và Mã sinh viên!');
                                                      btn.innerHTML = originalHTML;
                                                      btn.disabled = false;
                                                      return;
                                                    }
                                                    try {
                                                      const res = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000'}/api/v1/agents/event/register`, {
                                                        method: 'POST',
                                                        headers: { 'Content-Type': 'application/json' },
                                                        body: JSON.stringify(body),
                                                      });
                                                      if (res.ok) {
                                                        btn.innerHTML = '<span class="material-symbols-outlined text-[18px]">check_circle</span> Đăng ký thành công!';
                                                        btn.className = 'w-full mt-2 py-3 bg-green-600 text-white rounded-xl text-sm font-bold flex items-center justify-center gap-2 transition-all';
                                                        sendMessage(`Tôi đã đăng ký tham gia sự kiện "${widgetData.event_name}" thành công.`);
                                                      } else { throw new Error('Server error'); }
                                                    } catch {
                                                      btn.innerHTML = '<span class="material-symbols-outlined text-[18px]">error</span> Lỗi, vui lòng thử lại';
                                                      btn.disabled = false;
                                                      setTimeout(() => { if(!btn.disabled) btn.innerHTML = originalHTML; btn.disabled=false; }, 3000);
                                                    }
                                                  }}
                                                >
                                                  <span className='material-symbols-outlined text-[18px]'>how_to_reg</span>
                                                  Xác nhận đăng ký tham gia
                                                </button>
                                              </div>
                                            )}
                                          </div>
                                        );
                                      }
                                      if (widgetData.action === "event_reminder") {
                                      return (
                                        <div className="space-y-3">
                                          <h3 className="font-bold text-amber-700 dark:text-amber-300 flex items-center gap-2">
                                            <span className="material-symbols-outlined">notifications_active</span>
                                            Đặt nhắc nhở: {widgetData.event_name}
                                          </h3>
                                          <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 rounded-lg p-3 text-sm text-amber-800 dark:text-amber-200">
                                            📅 Ngày sự kiện: <strong>{widgetData.event_date}</strong><br/>
                                            🔔 Nhắc trước <strong>{widgetData.days_before} ngày</strong>.
                                          </div>
                                          <div>
                                            <label className="text-xs font-semibold text-slate-600 dark:text-slate-400 block mb-1">Email nhận nhắc nhở</label>
                                            <input id={`reminder-email-${widgetData.event_id}`} type="email" className="w-full text-sm p-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700" placeholder="Email sinh viên..." />
                                          </div>
                                          <div>
                                            <label className="text-xs font-semibold text-slate-600 dark:text-slate-400 block mb-1">Mã sinh viên</label>
                                            <input id={`reminder-msv-${widgetData.event_id}`} type="text" className="w-full text-sm p-2 rounded-lg border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-700" placeholder="VD: 21A12345" />
                                          </div>
                                          <button
                                            className="w-full mt-2 py-2.5 bg-amber-500 hover:bg-amber-600 text-white rounded-lg text-sm font-bold flex items-center justify-center gap-2 transition-colors"
                                            onClick={async (e) => {
                                              const btn = e.currentTarget;
                                              btn.innerHTML = '<span class="material-symbols-outlined animate-spin text-[18px]">sync</span> Đang đặt nhắc nhở...';
                                              btn.disabled = true;
                                              const body = {
                                                event_id: widgetData.event_id,
                                                event_name: widgetData.event_name,
                                                event_date: widgetData.event_date,
                                                days_before: widgetData.days_before,
                                                email: (document.getElementById(`reminder-email-${widgetData.event_id}`) as HTMLInputElement)?.value || "",
                                                ma_sinh_vien: (document.getElementById(`reminder-msv-${widgetData.event_id}`) as HTMLInputElement)?.value || "",
                                              };
                                              try {
                                                const res = await fetch(`${process.env.REACT_APP_API_URL || 'http://localhost:8000'}/api/v1/agents/event/set-reminder`, {
                                                  method: "POST",
                                                  headers: { "Content-Type": "application/json" },
                                                  body: JSON.stringify(body),
                                                });
                                                if (res.ok) {
                                                  btn.innerHTML = '<span class="material-symbols-outlined text-[18px]">check_circle</span> Đã đặt nhắc nhở!';
                                                  btn.classList.replace("bg-amber-500", "bg-green-600");
                                                  sendMessage(`Tôi đã đặt nhắc nhở cho sự kiện "${widgetData.event_name}".`);
                                                } else { throw new Error(); }
                                              } catch {
                                                btn.innerHTML = '<span class="material-symbols-outlined text-[18px]">error</span> Lỗi, thử lại';
                                                btn.disabled = false;
                                              }
                                            }}
                                          >
                                            <span className="material-symbols-outlined text-[18px]">alarm_add</span>
                                            Đặt nhắc nhở ngay
                                          </button>
                                        </div>
                                      );
                                    }
                                  }
                                } catch (e) {
                                  console.error("Failed to parse widget JSON", e);
                                }
                                return null;
                              })()}
                            </div>
                          )}
                          {/* --- END WIDGET PARSER --- */}

                          {/* Workspace Trigger Button within the message content if email detected */}
                          {!msg.streaming && agent === "tuyendung" && msg.text.includes("@") && (
                            <button
                              onClick={() => {
                                const metadataMatch = msg.text.match(/<job_metadata>([\s\S]*?)<\/job_metadata>/);
                                if (metadataMatch) {
                                  try {
                                    let jsonStr = metadataMatch[1].trim();
                                    jsonStr = jsonStr.replace(/^```json\s*|```$/g, "").trim();
                                    const data = JSON.parse(jsonStr);
                                    setWorkspaceData({
                                      title: data.title || data.position || "Vị trí ứng tuyển",
                                      company: data.company || "Công ty",
                                      matchScore: data.match_score || data.matchScore || 0,
                                      jdSummary: data.jd_summary || data.jdSummary || "Phân tích JD chi tiết...",
                                      hrEmail: data.hr_email || data.hrEmail || "",
                                      suggestedLetter: data.suggested_letter || data.suggestedLetter || "",
                                    });
                                  } catch (e) {
                                    console.error("Failed to parse metadata", e);
                                  }
                                } else {
                                  const emailMatch = msg.text.match(/([a-zA-Z0-9._-]+@[a-zA-Z0-9._-]+\.[a-zA-Z0-9_-]+)/);
                                  const scoreMatch = msg.text.match(/(\d+)\/100/);
                                  if (emailMatch) {
                                    setWorkspaceData(prevWS => ({
                                      ...prevWS,
                                      title: "Vị trí ứng tuyển (Chưa rõ)",
                                      company: "N/A",
                                      jdSummary: "Vui lòng xem chi tiết trên khung chat.",
                                      hrEmail: emailMatch[0],
                                      matchScore: scoreMatch ? parseInt(scoreMatch[1]) : 85
                                    }));
                                  }
                                }
                                setWorkspaceOpen(true);
                              }}
                              className="mt-2 flex items-center gap-2 px-4 py-2 bg-primary/10 hover:bg-primary/20 text-primary rounded-xl text-xs font-bold transition-all border border-primary/20 w-fit"
                            >
                              <span className="material-symbols-outlined text-[18px]">rocket_launch</span>
                              Mở Không gian Ứng tuyển chuyên sâu
                            </button>
                          )}
                        </div>

                        {/* FEEDBACK BUTTONS */}
                        {!msg.streaming && msg.id !== 1 && (
                          <div className="flex items-center gap-2 mt-1 ml-1 opacity-0 group-hover:opacity-100 transition-opacity">
                            <button
                              onClick={() => {
                                setAllMessages(prev => {
                                  const msgs = [...(prev[sessionId] || [])];
                                  const idx = msgs.findIndex(m => m.id === msg.id);
                                  if (idx !== -1) msgs[idx] = { ...msgs[idx], feedback: "up" };
                                  return { ...prev, [sessionId]: msgs };
                                });
                              }}
                              className={`p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors ${msg.feedback === 'up' ? 'text-green-500' : 'text-slate-400'}`}
                            >
                              <span className={`material-symbols-outlined text-[16px] ${msg.feedback === 'up' ? 'fill-1' : ''}`}>thumb_up</span>
                            </button>
                            <button
                              onClick={() => {
                                setAllMessages(prev => {
                                  const msgs = [...(prev[sessionId] || [])];
                                  const idx = msgs.findIndex(m => m.id === msg.id);
                                  if (idx !== -1) msgs[idx] = { ...msgs[idx], feedback: "down" };
                                  return { ...prev, [sessionId]: msgs };
                                });
                              }}
                              className={`p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors ${msg.feedback === 'down' ? 'text-red-500' : 'text-slate-400'}`}
                            >
                              <span className={`material-symbols-outlined text-[16px] ${msg.feedback === 'down' ? 'fill-1' : ''}`}>thumb_down</span>
                            </button>
                            <span className="text-[10px] text-slate-400 ml-1">Cải thiện phản hồi</span>
                          </div>
                        )}
                        {/* Navigation Cards — only for chatbot greeting */}
                        {msg.id === 1 && agent === "chatbot" && onSelectAgent && (
                          <AgentNavigationCards
                            onSelectAgent={onSelectAgent}
                            onSendMessage={(q) => sendMessage(q)}
                          />
                        )}

                        {/* Suggestions (only for the initial greeting or when relevant) */}
                        {msg.id === 1 && suggestions.length > 0 && agent !== "chatbot" && (
                          <div className="mt-4 flex flex-wrap gap-2">
                            {suggestions.map((q, idx) => (
                              <button
                                key={idx}
                                onClick={() => sendMessage(q)}
                                className="bg-primary/5 hover:bg-primary/10 text-primary text-[13px] px-3.5 py-1.5 rounded-full border border-primary/20 transition-all hover:shadow-sm"
                              >
                                {q}
                              </button>
                            ))}
                          </div>
                        )}

                        {/* Sources */}
                        {msg.sources && msg.sources.length > 0 && (
                          <div className="mt-2 flex flex-wrap gap-2">
                            {msg.sources.filter(Boolean).map((src, i) => (
                              <a
                                key={i}
                                href={src}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-[11px] text-primary underline underline-offset-2 hover:text-primary/80 truncate max-w-[240px]"
                              >
                                📄 {src.split("/").pop() || src}
                              </a>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  );
                } else {
                  return (
                    <div key={msg.id} className="flex items-start gap-4 max-w-3xl ml-auto flex-row-reverse">
                      <div className="size-10 rounded-full bg-slate-200 dark:bg-slate-700 flex items-center justify-center shrink-0">
                        <span className="material-symbols-outlined text-slate-500">person</span>
                      </div>
                      <div className="flex flex-col gap-1 items-end">
                        <div className="flex items-center gap-2">
                          <span className="text-[10px] text-slate-400">Vừa xong</span>
                          <span className="text-xs font-bold text-slate-500 uppercase">Bạn</span>
                        </div>
                        <div className="bg-primary text-white p-4 rounded-2xl rounded-tr-none shadow-lg shadow-primary/10 leading-relaxed whitespace-pre-wrap">
                          {msg.text}
                        </div>
                      </div>
                    </div>
                  );
                }
              })}
              <div ref={messagesEndRef} />
            </>
          ) : (
            <div className="flex-1 min-h-0 bg-slate-50 dark:bg-slate-900 flex flex-col p-1 animate-in zoom-in-95 duration-300">
              <JobApplicationDashboard jobData={workspaceData} />
            </div>
          )}
        </div>

        {/* Chat input - Only show if not in workspace or keep it minimized? 
            Let's hide it in workspace mode for full focus as requested.
        */}
        {!workspaceOpen && (
          <div className="shrink-0">
            <ChatInput onSend={sendMessage} />
          </div>
        )}
      </div>

      {agent === "tuyendung" && !workspaceOpen && (
        <RecruitmentPanel
          onSendCV={(file) => sendMessage("Nhờ AI đánh giá CV giúp tôi", file)}
          onQuickSearch={(query) => sendMessage(query)}
        />
      )}

      {/* JOB APPLICATION WORKSPACE OVERLAY */}
      <JobApplicationWorkspace
        isOpen={workspaceOpen}
        onClose={() => setWorkspaceOpen(false)}
        jobData={workspaceData}
        onSend={(email, title, letter) => {
          sendMessage(
            `Đồng ý. Hãy gửi email ứng tuyển tới ${email} cho vị trí ${title} với nội dung:\n\n${letter}`,
            lastCvFile
          );
        }}
      />
    </div>
  );
};

export default MainChat;
