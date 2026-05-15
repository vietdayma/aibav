import React, { useState } from 'react';

interface JobApplicationWorkspaceProps {
  isOpen: boolean;
  onClose: () => void;
  jobData: {
    title: string;
    company: string;
    matchScore: number;
    jdSummary: string;
    hrEmail: string;
    suggestedLetter: string;
  };
  onSend: (email: string, title: string, letter: string) => void;
}

const JobApplicationWorkspace: React.FC<JobApplicationWorkspaceProps> = ({ 
  isOpen, 
  onClose, 
  jobData, 
  onSend 
}) => {
  const [letter, setLetter] = useState(jobData.suggestedLetter);
  const [isSending, setIsSending] = useState(false);

  // Sync letter when jobData changes
  React.useEffect(() => {
    setLetter(jobData.suggestedLetter);
  }, [jobData.suggestedLetter]);

  if (!isOpen) return null;

  const handleSend = async () => {
    setIsSending(true);
    await onSend(jobData.hrEmail, jobData.title, letter);
    setIsSending(false);
    onClose();
  };

  // Radial Progress Circle Logic
  const radius = 36;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (jobData.matchScore / 100) * circumference;

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 md:p-8 bg-slate-900/60 backdrop-blur-md animate-in fade-in duration-300">
      <div className="bg-white dark:bg-slate-900 w-full max-w-6xl h-full max-h-[850px] rounded-3xl shadow-2xl overflow-hidden border border-white/20 dark:border-slate-800 flex flex-col md:flex-row shadow-primary/5">
        
        {/* Left Panel: JD Info */}
        <div className="w-full md:w-5/12 bg-slate-50 dark:bg-slate-800/50 p-6 md:p-8 overflow-y-auto border-r border-slate-200 dark:border-slate-800 custom-scrollbar">
          <button 
            onClick={onClose}
            className="mb-6 flex items-center gap-2 text-slate-500 hover:text-slate-900 dark:hover:text-white transition-colors group"
          >
            <span className="material-symbols-outlined text-[20px] group-hover:-translate-x-1 transition-transform">arrow_back</span>
            <span className="text-sm font-medium">Quay lại Chat</span>
          </button>

          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-bold text-slate-900 dark:text-white mb-2 leading-tight">
                {jobData.title}
              </h1>
              <p className="text-slate-500 font-medium flex items-center gap-2">
                <span className="material-symbols-outlined text-[18px]">business</span>
                {jobData.company}
              </p>
            </div>

            <div className="bg-white dark:bg-slate-800 rounded-2xl p-6 shadow-sm border border-slate-100 dark:border-slate-700/50">
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-widest mb-4">Phân tích JD</h3>
              <div className="prose dark:prose-invert prose-sm max-w-none text-slate-600 dark:text-slate-400 leading-relaxed">
                {jobData.jdSummary}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="p-4 rounded-xl bg-primary/5 border border-primary/10">
                <p className="text-[10px] uppercase font-bold text-primary tracking-wider mb-1">HR Contact</p>
                <p className="text-xs font-medium text-slate-700 dark:text-slate-300 truncate">{jobData.hrEmail}</p>
              </div>
              <div className="p-4 rounded-xl bg-slate-100 dark:bg-slate-800 border border-transparent">
                <p className="text-[10px] uppercase font-bold text-slate-500 tracking-wider mb-1">Status</p>
                <p className="text-xs font-medium text-slate-700 dark:text-slate-300">Ready to Apply</p>
              </div>
            </div>
          </div>
        </div>

        {/* Right Panel: Application Workspace */}
        <div className="flex-1 flex flex-col p-6 md:p-8 bg-white dark:bg-slate-900 relative">
          
          {/* Header Actions */}
          <div className="flex items-center justify-between mb-8">
            <div className="flex items-center gap-4">
              {/* Radial Progress */}
              <div className="relative size-16 flex items-center justify-center">
                <svg className="size-full -rotate-90">
                  <circle
                    cx="32" cy="32" r={radius}
                    className="stroke-slate-100 dark:stroke-slate-800 fill-none"
                    strokeWidth="6"
                  />
                  <circle
                    cx="32" cy="32" r={radius}
                    className="stroke-primary fill-none transition-all duration-1000 ease-out"
                    strokeWidth="6"
                    strokeDasharray={circumference}
                    strokeDashoffset={offset}
                    strokeLinecap="round"
                  />
                </svg>
                <span className="absolute text-sm font-bold text-slate-900 dark:text-white">{jobData.matchScore}%</span>
              </div>
              <div>
                <h2 className="text-lg font-bold text-slate-900 dark:text-white">Match Score</h2>
                <p className="text-xs text-slate-500">Độ phù hợp của CV với vị trí này</p>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button className="p-2.5 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 transition-colors">
                <span className="material-symbols-outlined">refresh</span>
              </button>
              <button className="p-2.5 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 transition-colors">
                <span className="material-symbols-outlined">more_horiz</span>
              </button>
            </div>
          </div>

          {/* Email Editor Card */}
          <div className="flex-1 flex flex-col bg-slate-50 dark:bg-slate-800/30 rounded-3xl border border-slate-100 dark:border-slate-800 p-1">
             <div className="flex items-center gap-3 p-4 border-b border-slate-200/50 dark:border-slate-800/50">
               <div className="size-8 rounded-lg bg-blue-500/10 text-blue-500 flex items-center justify-center">
                 <span className="material-symbols-outlined text-[20px]">mail</span>
               </div>
               <div className="flex flex-col">
                 <p className="text-xs font-bold text-slate-900 dark:text-white">Cover Letter soạn bởi AI</p>
                 <p className="text-[10px] text-slate-500">Người nhận: {jobData.hrEmail}</p>
               </div>
             </div>
             
             <textarea 
               value={letter}
               onChange={(e) => setLetter(e.target.value)}
               className="flex-1 w-full bg-transparent p-6 text-[14.5px] leading-relaxed text-slate-700 dark:text-slate-300 focus:outline-none resize-none custom-scrollbar"
               placeholder="Write your cover letter here..."
             />
          </div>

          {/* Footer CTA */}
          <div className="mt-8 flex items-center justify-between">
            <p className="text-xs text-slate-500 max-w-[200px]">
              Tệp CV của bạn sẽ được đính kèm tự động vào email này.
            </p>
            <button 
              onClick={handleSend}
              disabled={isSending}
              className={`px-8 py-3.5 rounded-2xl bg-primary text-white font-bold shadow-lg shadow-primary/20 hover:bg-blue-600 transition-all flex items-center gap-3 active:scale-95 ${isSending ? 'opacity-70 cursor-not-allowed' : ''}`}
            >
              {isSending ? (
                <div className="size-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              ) : (
                <span className="material-symbols-outlined">send</span>
              )}
              {isSending ? 'Đang gửi...' : 'Nộp CV & Gửi Email'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default JobApplicationWorkspace;
