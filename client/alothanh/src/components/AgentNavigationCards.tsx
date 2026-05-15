import React from "react";

interface Agent {
  key: string;
  label: string;
  icon: string;
  desc: string;
  color: string;
  gradient: string;
  badge?: string;
  examples: string[];
}

export const NAV_AGENTS: Agent[] = [
  {
    key: "quydinh",
    label: "Quy định & Quy chế",
    icon: "gavel",
    desc: "Điều lệ, quy chế đào tạo, chuẩn đầu ra, điểm rèn luyện",
    color: "#dc2626",
    gradient: "from-red-500 to-rose-600",
    badge: "Phổ biến nhất",
    examples: ["Điều kiện tốt nghiệp?", "Quy chế thi cử?", "Mức học phí 2025?"],
  },
  {
    key: "hocbong",
    label: "Học bổng sinh viên",
    icon: "school",
    desc: "Tra cứu học bổng, điều kiện xét duyệt, hướng dẫn đăng ký",
    color: "#2563eb",
    gradient: "from-blue-500 to-indigo-600",
    examples: ["Học bổng KKHT 2025?", "Điều kiện xét duyệt?", "Hạn nộp hồ sơ?"],
  },
  {
    key: "tuyendung",
    label: "Tuyển dụng & Việc làm",
    icon: "person_search",
    desc: "Tìm việc, đánh giá CV, phân tích Job Description, gửi CV tự động",
    color: "#7c3aed",
    gradient: "from-violet-500 to-purple-700",
    badge: "AI nâng cao",
    examples: ["Tìm việc Fintech?", "Đánh giá CV của tôi", "JD này phù hợp tôi không?"],
  },
  {
    key: "nghiencuu",
    label: "Nghiên cứu khoa học",
    icon: "science",
    desc: "Tìm bài báo, tóm tắt tài liệu, tạo đề cương NCKH, peer review",
    color: "#059669",
    gradient: "from-emerald-500 to-teal-600",
    examples: ["Tìm paper về Fintech", "Tóm tắt bài báo này", "Tạo đề cương NCKH"],
  },
  {
    key: "sukien",
    label: "Sự kiện & Hội thảo",
    icon: "event_upcoming",
    desc: "Sự kiện sắp diễn ra, đăng ký tham dự, nhắc nhở lịch",
    color: "#d97706",
    gradient: "from-amber-500 to-orange-600",
    examples: ["Sự kiện tháng này?", "Đăng ký workshop AI", "Điểm rèn luyện sự kiện?"],
  },
  {
    key: "it_study",
    label: "Hỗ trợ học tập IT",
    icon: "terminal",
    desc: "Giải đáp môn học CNTT, debug code, tìm giáo trình, gia sư AI",
    color: "#0891b2",
    gradient: "from-cyan-500 to-sky-600",
    examples: ["Giải thích OOP?", "Debug Python code", "Tìm slide môn CSDL?"],
  },
  {
    key: "plagiarism",
    label: "Kiểm tra đạo văn",
    icon: "balance",
    desc: "Phát hiện trùng lặp, xuất báo cáo, kiểm tra liêm chính học thuật",
    color: "#64748b",
    gradient: "from-slate-500 to-gray-600",
    examples: ["Kiểm tra đồ án tôi", "Báo cáo trùng lặp?", "Tỷ lệ đạo văn cho phép?"],
  },
];

interface AgentNavigationCardsProps {
  onSelectAgent: (agentKey: string) => void;
  onSendMessage: (msg: string) => void;
}

const AgentNavigationCards: React.FC<AgentNavigationCardsProps> = ({
  onSelectAgent,
  onSendMessage,
}) => {
  return (
    <div className="w-full mt-5 mb-2">
      {/* Section header */}
      <div className="flex items-center gap-2 mb-4">
        <div className="h-px flex-1 bg-gradient-to-r from-transparent via-slate-200 dark:via-slate-700 to-transparent" />
        <span className="text-[11px] font-bold text-slate-400 uppercase tracking-widest px-2 select-none">
          Các chuyên gia hỗ trợ
        </span>
        <div className="h-px flex-1 bg-gradient-to-r from-transparent via-slate-200 dark:via-slate-700 to-transparent" />
      </div>

      {/* Agent grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {NAV_AGENTS.map((agent) => (
          <div
            key={agent.key}
            className="group relative bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-2xl overflow-hidden cursor-pointer hover:shadow-lg hover:-translate-y-0.5 transition-all duration-200"
            onClick={() => onSelectAgent(agent.key)}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => e.key === "Enter" && onSelectAgent(agent.key)}
            aria-label={`Chuyển sang ${agent.label}`}
          >
            {/* Gradient accent bar */}
            <div
              className={`absolute top-0 left-0 right-0 h-0.5 bg-gradient-to-r ${agent.gradient} opacity-0 group-hover:opacity-100 transition-opacity`}
            />

            <div className="p-4">
              {/* Header row */}
              <div className="flex items-start justify-between gap-2 mb-2">
                <div className="flex items-center gap-3">
                  {/* Icon circle */}
                  <div
                    className="w-9 h-9 rounded-xl flex items-center justify-center flex-shrink-0 transition-transform group-hover:scale-110"
                    style={{ background: `${agent.color}15`, color: agent.color }}
                  >
                    <span className="material-symbols-outlined text-[18px]">{agent.icon}</span>
                  </div>
                  <div>
                    <div className="flex items-center gap-1.5 flex-wrap">
                      <span className="text-sm font-bold text-slate-800 dark:text-slate-100">
                        {agent.label}
                      </span>
                      {agent.badge && (
                        <span
                          className="text-[9px] font-bold px-1.5 py-0.5 rounded-full uppercase tracking-wide"
                          style={{
                            background: `${agent.color}18`,
                            color: agent.color,
                          }}
                        >
                          {agent.badge}
                        </span>
                      )}
                    </div>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400 leading-snug mt-0.5">
                      {agent.desc}
                    </p>
                  </div>
                </div>

                {/* Arrow */}
                <div
                  className="w-6 h-6 rounded-lg flex items-center justify-center flex-shrink-0 mt-0.5 opacity-0 group-hover:opacity-100 transition-all translate-x-1 group-hover:translate-x-0"
                  style={{ background: `${agent.color}15` }}
                >
                  <span
                    className="material-symbols-outlined text-[14px]"
                    style={{ color: agent.color }}
                  >
                    arrow_forward
                  </span>
                </div>
              </div>

              {/* Example questions */}
              <div className="flex flex-wrap gap-1.5 mt-3">
                {agent.examples.map((ex, i) => (
                  <button
                    key={i}
                    onClick={(e) => {
                      e.stopPropagation();
                      onSelectAgent(agent.key);
                      // small delay to let agent change first
                      setTimeout(() => onSendMessage(ex), 80);
                    }}
                    className="text-[11px] px-2.5 py-1 rounded-full border transition-all hover:shadow-sm"
                    style={{
                      borderColor: `${agent.color}30`,
                      color: agent.color,
                      background: `${agent.color}08`,
                    }}
                    onMouseEnter={(e) => {
                      (e.currentTarget as HTMLElement).style.background = `${agent.color}18`;
                    }}
                    onMouseLeave={(e) => {
                      (e.currentTarget as HTMLElement).style.background = `${agent.color}08`;
                    }}
                  >
                    {ex}
                  </button>
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Footer note */}
      <p className="text-center text-[11px] text-slate-400 mt-4 mb-1">
        💡 Bạn cũng có thể nhập câu hỏi bên dưới — tôi sẽ tự động điều hướng đến chuyên gia phù hợp.
      </p>
    </div>
  );
};

export default AgentNavigationCards;
