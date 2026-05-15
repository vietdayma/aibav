import React, { useState, useRef, useEffect } from "react";

interface ChatInputProps {
  onSend: (text: string, file?: File | null) => void;
}

const ChatInput: React.FC<ChatInputProps> = ({ onSend }) => {
  const [value, setValue] = useState("");
  const [isListening, setIsListening] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const recognitionRef = useRef<any>(null);

  const handleSend = (e?: React.FormEvent) => {
    e?.preventDefault();
    if (value.trim() || selectedFile) {
      onSend(value, selectedFile);
      setValue("");
      setSelectedFile(null);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setSelectedFile(file);
    }
  };

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 128)}px`;
    }
  }, [value]);

  // Setup Speech Recognition
  useEffect(() => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (SpeechRecognition) {
      const recognition = new SpeechRecognition();
      recognition.lang = "vi-VN";
      recognition.continuous = false;
      recognition.interimResults = true;

      recognition.onresult = (event: any) => {
        let transcript = "";
        for (let i = 0; i < event.results.length; i++) {
          transcript += event.results[i][0].transcript;
        }
        setValue(transcript);
      };

      recognition.onend = () => {
        setIsListening(false);
      };

      recognition.onerror = () => {
        setIsListening(false);
      };

      recognitionRef.current = recognition;
    }
  }, []);

  const toggleMic = () => {
    if (!recognitionRef.current) {
      alert("Trình duyệt của bạn không hỗ trợ ghi âm giọng nói.");
      return;
    }

    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      recognitionRef.current.start();
      setIsListening(true);
    }
  };

  return (
    <div className="p-6 bg-gradient-to-t from-background-light dark:from-background-dark via-background-light/95 dark:via-background-dark/95 to-transparent pb-8">
      <div className="max-w-4xl mx-auto">
        {/* File Preview */}
        {selectedFile && (
          <div className="mb-3 flex items-center gap-2 p-2 bg-slate-100 dark:bg-slate-800 rounded-xl w-fit animate-in fade-in slide-in-from-bottom-2 duration-300 border border-slate-200 dark:border-slate-700">
            <span className="material-symbols-outlined text-primary text-xl">description</span>
            <div className="flex flex-col">
              <span className="text-xs font-bold text-slate-700 dark:text-slate-200 truncate max-w-[200px]">{selectedFile.name}</span>
              <span className="text-[10px] text-slate-500 uppercase">{(selectedFile.size / 1024).toFixed(1)} KB</span>
            </div>
            <button
              type="button"
              onClick={() => setSelectedFile(null)}
              className="ml-2 hover:text-red-500 text-slate-400 transition-colors"
            >
              <span className="material-symbols-outlined text-[18px]">close</span>
            </button>
          </div>
        )}

        <form
          onSubmit={handleSend}
          className="relative bg-white dark:bg-slate-800 rounded-2xl shadow-xl shadow-slate-200/50 dark:shadow-none border border-slate-200 dark:border-slate-700 p-2 group transition-all focus-within:ring-2 ring-primary/20"
        >
          <input
            type="file"
            ref={fileInputRef}
            className="hidden"
            onChange={handleFileChange}
            accept=".pdf,.docx,.doc,.txt,image/*"
          />
          <div className="flex items-center gap-2">
            {/* Action Buttons */}
            <div className="flex gap-1 pl-2 shrink-0">
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="p-2 text-slate-400 hover:text-primary hover:bg-slate-50 dark:hover:bg-slate-700 rounded-xl transition-all"
                title="Đính kèm file (PDF, Docx, Ảnh...)"
              >
                <span className="material-symbols-outlined">add_circle</span>
              </button>
            </div>

            {/* Main Input */}
            <textarea
              ref={textareaRef}
              className="flex-1 bg-transparent border-none focus:ring-0 text-slate-800 dark:text-slate-100 text-sm py-3 resize-none max-h-32 custom-scrollbar outline-none leading-normal"
              placeholder="Đặt câu hỏi, dán văn bản hoặc tải file lên..."
              rows={1}
              value={value}
              onChange={(e) => setValue(e.target.value)}
              onKeyDown={handleKeyDown}
            />

            {/* Voice & Send */}
            <div className="flex gap-1 pr-2 shrink-0">
              <button
                type="button"
                onClick={toggleMic}
                className={`p-2 rounded-xl transition-all ${isListening
                  ? "text-red-500 bg-red-50 dark:bg-red-500/20 animate-pulse"
                  : "text-slate-400 hover:text-primary hover:bg-slate-50 dark:hover:bg-slate-700"
                  }`}
                title={isListening ? "Đang ghi âm... Nhấp để dừng" : "Ghi âm giọng nói"}
              >
                <span className="material-symbols-outlined">{isListening ? "stop_circle" : "mic"}</span>
              </button>
              <button
                type="submit"
                disabled={!value.trim() && !selectedFile}
                className={`size-10 rounded-xl flex items-center justify-center transition-all ${value.trim() || selectedFile
                  ? "bg-primary text-white shadow-lg shadow-primary/30 hover:scale-105 active:scale-95"
                  : "bg-slate-100 dark:bg-slate-700 text-slate-400 cursor-not-allowed"
                  }`}
              >
                <span className="material-symbols-outlined fill-1" style={{ fontVariationSettings: "'FILL' 1" }}>send</span>
              </button>
            </div>
          </div>
        </form>
        <p className="text-center text-[10px] text-slate-400 mt-3 font-medium uppercase tracking-widest">
          AI có thể mắc lỗi, cần kiểm tra lại thông tin • Phiên bản 1.0
        </p>
      </div>
    </div>
  );
};

export default ChatInput;