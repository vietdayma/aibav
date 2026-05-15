import React, { useState, useEffect } from 'react';

interface JobApplication {
  id: string;
  title: string;
  company: string;
  matchScore: number;
  status: 'Applying' | 'Sent' | 'Interview' | 'Rejected';
  hrEmail: string;
  jdSummary: string;
  suggestedLetter: string;
}

interface JobDashboardProps {
  jobData?: {
    title: string;
    company: string;
    matchScore: number;
    jdSummary: string;
    hrEmail: string;
    suggestedLetter: string;
  };
}

const JobApplicationDashboard: React.FC<JobDashboardProps> = ({ jobData }) => {
  const [applications, setApplications] = useState<JobApplication[]>([
    {
      id: '1',
      title: jobData?.title || 'Senior UI/UX Designer',
      company: jobData?.company || 'Innovate Solutions Inc.',
      matchScore: jobData?.matchScore || 85,
      status: 'Applying',
      hrEmail: jobData?.hrEmail || 'hr@innovate.com',
      jdSummary: jobData?.jdSummary || 'Vị trí này yêu cầu 5+ năm kinh nghiệm trong thiết kế UI/UX, thành thạo Figma và có kinh nghiệm làm việc với hệ thống AI.',
      suggestedLetter: jobData?.suggestedLetter || 'Kính gửi bộ phận Tuyển dụng,\n\nTôi là sinh viên Học viện Ngân hàng, tôi viết email này để ứng tuyển vào vị trí Senior UI/UX Designer...'
    }
  ]);

  const [selectedApp, setSelectedApp] = useState<JobApplication>(applications[0]);
  const [activeLetter, setActiveLetter] = useState(selectedApp.suggestedLetter);

  // Sync with live jobData from MainChat
  useEffect(() => {
    if (jobData && jobData.title !== "Chưa chọn vị trí") {
      const newApp: JobApplication = {
        id: 'live-' + Date.now(),
        title: jobData.title,
        company: jobData.company,
        matchScore: jobData.matchScore,
        status: 'Applying',
        hrEmail: jobData.hrEmail,
        jdSummary: jobData.jdSummary,
        suggestedLetter: jobData.suggestedLetter,
      };
      setApplications([newApp]);
      setSelectedApp(newApp);
      setActiveLetter(newApp.suggestedLetter);
    }
  }, [jobData]);

  const handleSelectApp = (app: JobApplication) => {
    setSelectedApp(app);
    setActiveLetter(app.suggestedLetter);
  };

  const radius = 45;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (selectedApp.matchScore / 100) * circumference;

  return (
    <div className="flex-1 h-full bg-slate-50 dark:bg-slate-950 overflow-hidden flex flex-col md:flex-row p-2 md:p-4 gap-4 transition-all duration-500 animate-in fade-in slide-in-from-bottom-4">
      
      {/* List Panel - Glassmorphism */}
      <div className="w-full md:w-64 flex flex-col gap-3 shrink-0">
        <div className="flex items-center justify-between mb-1 px-2">
          <h2 className="text-lg font-bold bg-gradient-to-r from-primary to-blue-400 bg-clip-text text-transparent">Job Hub</h2>
          <button className="p-2 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
            <span className="material-symbols-outlined text-[20px]">add</span>
          </button>
        </div>

        <div className="flex-1 overflow-y-auto space-y-3 custom-scrollbar">
          {applications.map((app) => (
            <div 
              key={app.id}
              onClick={() => handleSelectApp(app)}
              className={`p-4 rounded-3xl border transition-all cursor-pointer hover:scale-[1.02] active:scale-95 ${
                selectedApp.id === app.id 
                ? 'bg-white dark:bg-slate-900 border-primary/50 shadow-xl shadow-primary/5' 
                : 'bg-white/50 dark:bg-slate-900/50 border-slate-200 dark:border-slate-800'
              }`}
            >
              <div className="flex items-center justify-between mb-2">
                <div className={`px-2 py-0.5 rounded-full text-[9px] font-bold uppercase tracking-wider ${
                  app.status === 'Sent' ? 'bg-green-100 text-green-600' : 'bg-primary/10 text-primary'
                }`}>
                  {app.status}
                </div>
                <p className="text-[10px] font-bold text-slate-400">{app.matchScore}% Match</p>
              </div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-white truncate">{app.title}</h3>
              <p className="text-[11px] text-slate-500 font-medium">{app.company}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Main Workspace - Premium Design */}
      <div className="flex-1 bg-white/80 dark:bg-slate-900/80 backdrop-blur-xl rounded-[40px] border border-white/20 dark:border-slate-800 shadow-2xl flex flex-col md:flex-row overflow-hidden">
        
        {/* Left: Detail */}
        <div className="w-full md:w-1/2 p-8 border-r border-slate-100 dark:border-slate-800/50 overflow-y-auto custom-scrollbar">
          <div className="flex items-center gap-4 mb-8">
            <div className="size-14 rounded-2xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center p-2 shadow-inner">
               <span className="material-symbols-outlined text-3xl text-slate-400">business</span>
            </div>
            <div>
              <h1 className="text-2xl font-black text-slate-900 dark:text-white leading-tight">{selectedApp.title}</h1>
              <p className="text-slate-500 font-semibold">{selectedApp.company}</p>
            </div>
          </div>

          <div className="space-y-8">
            <div className="flex gap-4">
              <div className="flex-1 p-5 rounded-3xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-700/50">
                 <p className="text-[10px] uppercase font-bold text-slate-400 mb-2">Location</p>
                 <p className="text-xs font-bold text-slate-700 dark:text-slate-300">Hanoi, Vietnam</p>
              </div>
              <div className="flex-1 p-5 rounded-3xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-700/50">
                 <p className="text-[10px] uppercase font-bold text-slate-400 mb-2">Work Type</p>
                 <p className="text-xs font-bold text-slate-700 dark:text-slate-300">Full-time / Remote</p>
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-4 px-1">
                <h3 className="text-sm font-black text-slate-900 dark:text-white">Role Overview</h3>
                <span className="material-symbols-outlined text-slate-400 text-[18px]">info</span>
              </div>
              <div className="p-6 rounded-[32px] bg-slate-50/50 dark:bg-slate-800/20 border border-slate-100/50 dark:border-white/5 leading-relaxed text-[13.5px] text-slate-600 dark:text-slate-400">
                {selectedApp.jdSummary}
              </div>
            </div>
          </div>
        </div>

        {/* Right: AI Analysis & Email */}
        <div className="flex-1 flex flex-col bg-slate-50/30 dark:bg-black/10 p-8">
          <div className="flex items-center justify-between mb-8">
            <div className="flex items-center gap-4">
               {/* Radial Score */}
               <div className="relative size-20 flex items-center justify-center">
                  <svg className="size-full -rotate-90">
                    <circle cx="40" cy="40" r={radius} className="stroke-slate-200 dark:stroke-slate-800 fill-none" strokeWidth="8" />
                    <circle cx="40" cy="40" r={radius} className="stroke-primary fill-none transition-all duration-1000" strokeWidth="8" strokeDasharray={circumference} strokeDashoffset={offset} strokeLinecap="round" />
                  </svg>
                  <span className="absolute text-lg font-black text-primary">{selectedApp.matchScore}%</span>
               </div>
               <div>
                 <h2 className="text-lg font-black text-slate-900 dark:text-white">AI Analysis</h2>
                 <p className="text-xs text-slate-500 font-medium">Bạn có cơ hội cao trúng tuyển!</p>
               </div>
            </div>
            <button className="size-10 rounded-full bg-white dark:bg-slate-800 shadow-sm flex items-center justify-center text-slate-400 hover:text-primary transition-all">
              <span className="material-symbols-outlined">edit</span>
            </button>
          </div>

          <div className="flex-1 flex flex-col bg-white dark:bg-slate-900 rounded-[32px] shadow-2xl shadow-black/5 border border-slate-100 dark:border-slate-800 p-2 overflow-hidden">
            <div className="flex items-center gap-3 p-4 border-b border-slate-100 dark:border-slate-800">
               <div className="size-8 rounded-xl bg-primary/10 text-primary flex items-center justify-center">
                 <span className="material-symbols-outlined text-[18px]">auto_fix_high</span>
               </div>
               <div>
                <p className="text-[11px] font-black text-slate-900 dark:text-white uppercase tracking-wider">Email Workspace</p>
                <p className="text-[10px] text-slate-500">{selectedApp.hrEmail}</p>
               </div>
            </div>
            <textarea 
              value={activeLetter}
              onChange={(e) => setActiveLetter(e.target.value)}
              className="flex-1 p-6 bg-transparent text-[14px] leading-relaxed text-slate-600 dark:text-slate-400 focus:outline-none resize-none custom-scrollbar"
            />
          </div>

          <div className="mt-8 flex items-center justify-between gap-6">
            <div className="flex -space-x-3 overflow-hidden">
              <div className="inline-block size-8 rounded-full ring-2 ring-white dark:ring-slate-900 bg-slate-200"></div>
              <div className="inline-block size-8 rounded-full ring-2 ring-white dark:ring-slate-900 bg-slate-300"></div>
              <div className="inline-block size-8 rounded-full ring-2 ring-white dark:ring-slate-900 bg-slate-400 flex items-center justify-center text-[10px] font-bold text-white">+12</div>
            </div>
            <button className="flex-1 py-4 rounded-[24px] bg-primary hover:bg-blue-600 text-white font-black text-sm shadow-xl shadow-primary/20 transition-all flex items-center justify-center gap-3 active:scale-[0.98]">
              <span className="material-symbols-outlined">send</span>
              Submit Application via n8n
            </button>
          </div>
        </div>

      </div>
    </div>
  );
};

export default JobApplicationDashboard;
