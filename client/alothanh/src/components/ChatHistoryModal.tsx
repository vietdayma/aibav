import React, { useEffect, useRef } from "react";
import { ChatSession } from "../types";

interface ChatHistoryModalProps {
  isOpen: boolean;
  onClose: () => void;
  agentKey: string;
  agentLabel: string;
  agentIcon: string;
  sessions: ChatSession[];
  selectedSessionId: string | null;
  onSelectSession: (id: string) => void;
  onNewChat: () => void;
}

const ChatHistoryModal: React.FC<ChatHistoryModalProps> = ({
  isOpen,
  onClose,
  agentKey,
  agentLabel,
  agentIcon,
  sessions,
  selectedSessionId,
  onSelectSession,
  onNewChat,
}) => {
  const overlayRef = useRef<HTMLDivElement>(null);

  // Close on Escape key
  useEffect(() => {
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    if (isOpen) document.addEventListener("keydown", handleKey);
    return () => document.removeEventListener("keydown", handleKey);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const agentSessions = sessions.filter((s) => s.agent === agentKey);

  return (
    <div
      ref={overlayRef}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm animate-fade-in"
      onClick={(e) => {
        if (e.target === overlayRef.current) onClose();
      }}
    >
      <div className="bg-white dark:bg-slate-900 rounded-2xl shadow-2xl w-full max-w-md mx-4 max-h-[70vh] flex flex-col border border-slate-200 dark:border-slate-700 animate-scale-in">
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-100 dark:border-slate-800">
          <div className="flex items-center gap-3">
            <div className="size-9 rounded-lg bg-primary/10 flex items-center justify-center">
              <span className="material-symbols-outlined text-primary text-[20px]">
                {agentIcon}
              </span>
            </div>
            <div>
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                {agentLabel}
              </h2>
              <p className="text-[11px] text-slate-400">
                {agentSessions.length} đoạn hội thoại
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 transition-colors"
          >
            <span className="material-symbols-outlined text-[20px]">close</span>
          </button>
        </div>

        {/* New Chat Button */}
        <div className="px-4 pt-3 pb-1">
          <button
            onClick={() => {
              onNewChat();
              onClose();
            }}
            className="w-full flex items-center gap-2.5 px-4 py-2.5 rounded-xl bg-primary/5 hover:bg-primary/10 text-primary font-medium text-sm transition-all border border-primary/20 hover:border-primary/40"
          >
            <span className="material-symbols-outlined text-[18px]">add</span>
            Đoạn chat mới
          </button>
        </div>

        {/* Sessions List */}
        <div className="flex-1 overflow-y-auto px-4 py-2 custom-scrollbar">
          {agentSessions.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-10 text-slate-400">
              <span className="material-symbols-outlined text-[36px] mb-2 opacity-40">
                chat_bubble_outline
              </span>
              <p className="text-sm">Chưa có lịch sử chat</p>
            </div>
          ) : (
            <div className="space-y-1">
              {agentSessions.map((session, idx) => {
                const isActive = selectedSessionId === session.id;
                return (
                  <button
                    key={session.id}
                    onClick={() => {
                      onSelectSession(session.id);
                      onClose();
                    }}
                    className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-left transition-all group ${
                      isActive
                        ? "bg-primary/10 text-primary font-medium border border-primary/20"
                        : "text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/60"
                    }`}
                  >
                    <span
                      className={`material-symbols-outlined text-[16px] shrink-0 ${
                        isActive
                          ? "text-primary"
                          : "text-slate-300 dark:text-slate-600 group-hover:text-slate-500"
                      }`}
                    >
                      chat_bubble
                    </span>
                    <span className="text-sm truncate flex-1">
                      {session.title || "Đoạn chat"}
                    </span>
                    {isActive && (
                      <span className="text-[9px] text-primary/60 font-bold uppercase tracking-widest shrink-0">
                        hiện tại
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-5 py-3 border-t border-slate-100 dark:border-slate-800">
          <p className="text-[10px] text-slate-400 text-center">
            Nhấn vào chủ đề để tiếp tục cuộc hội thoại
          </p>
        </div>
      </div>
    </div>
  );
};

export default ChatHistoryModal;
