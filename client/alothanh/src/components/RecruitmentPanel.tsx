import React, { useRef, useState, DragEvent, useMemo } from 'react';

interface RecruitmentPanelProps {
    onSendCV: (file: File) => void;
    onQuickSearch: (query: string) => void;
}

export default function RecruitmentPanel({ onSendCV, onQuickSearch }: RecruitmentPanelProps) {
    const fileInputRef = useRef<HTMLInputElement>(null);
    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [isDragging, setIsDragging] = useState(false);

    // Xử lý tạo URL Preview cho PDF
    const filePreviewUrl = useMemo(() => {
        if (selectedFile && selectedFile.type === 'application/pdf') {
            return URL.createObjectURL(selectedFile);
        }
        return null;
    }, [selectedFile]);

    const handleContainerClick = () => {
        fileInputRef.current?.click();
    };

    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files.length > 0) {
            setSelectedFile(e.target.files[0]);
        }
    };

    const handleDragOver = (e: DragEvent<HTMLDivElement>) => {
        e.preventDefault();
        setIsDragging(true);
    };

    const handleDragLeave = (e: DragEvent<HTMLDivElement>) => {
        e.preventDefault();
        setIsDragging(false);
    };

    const handleDrop = (e: DragEvent<HTMLDivElement>) => {
        e.preventDefault();
        setIsDragging(false);
        if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
            setSelectedFile(e.dataTransfer.files[0]);
        }
    };

    return (
        <div className="w-80 bg-white dark:bg-slate-900 border-l border-slate-200 dark:border-slate-800 flex flex-col h-full shrink-0">
            <div className="p-4 border-b border-slate-100 dark:border-slate-800 flex items-center gap-2">
                <span className="material-symbols-outlined text-primary">person_search</span>
                <h2 className="font-bold text-slate-900 dark:text-white">Tuyển dụng & Việc làm</h2>
            </div>

            <div className="flex-1 overflow-y-auto p-6 space-y-8 custom-scrollbar">
                {/* CV Upload Section */}
                <div className="space-y-3">
                    <h3 className="text-xs font-bold text-slate-500 uppercase tracking-widest pl-1">Hồ sơ ứng viên</h3>

                    <div
                        className={`border-2 border-dashed rounded-xl p-8 flex flex-col items-center justify-center text-center transition-all cursor-pointer group
              ${isDragging
                                ? 'border-primary bg-primary/5 dark:bg-primary/10'
                                : 'border-slate-300 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800/50 hover:border-primary/50'
                            }`}
                        onClick={handleContainerClick}
                        onDragOver={handleDragOver}
                        onDragLeave={handleDragLeave}
                        onDrop={handleDrop}
                    >
                        <input
                            type="file"
                            className="hidden"
                            ref={fileInputRef}
                            onChange={handleFileChange}
                            accept=".pdf,.doc,.docx"
                        />
                        {selectedFile ? (
                            <>
                                {filePreviewUrl ? (
                                    <div className="w-full h-40 mb-3 border border-slate-200 dark:border-slate-700 justify-center flex items-center bg-slate-100 dark:bg-slate-800 rounded-lg overflow-hidden relative shadow-inner">
                                        <iframe
                                            src={filePreviewUrl + "#toolbar=0&navpanes=0&scrollbar=0"}
                                            className="w-[110%] h-[110%] pointer-events-none -mt-4"
                                            title="CV Preview" />
                                        <div className="absolute inset-0 ring-1 ring-inset ring-black/10 dark:ring-white/10 rounded-lg pointer-events-none" />
                                    </div>
                                ) : (
                                    <div className="size-14 rounded-full bg-green-500/10 text-green-600 flex items-center justify-center mb-4 transition-all shadow-sm">
                                        <span className="material-symbols-outlined text-3xl">check_circle</span>
                                    </div>
                                )}
                                <p className="text-[14px] font-semibold text-slate-700 dark:text-slate-300 mb-1 truncate w-full px-2" title={selectedFile.name}>
                                    {selectedFile.name}
                                </p>
                                <p className="text-xs text-slate-500 mt-2 hover:text-red-500 transition-colors" onClick={(e) => { e.stopPropagation(); setSelectedFile(null); fileInputRef.current!.value = ''; }}>
                                    Click để xóa file
                                </p>
                            </>
                        ) : (
                            <>
                                <div className={`size-14 rounded-full flex items-center justify-center mb-4 transition-all shadow-sm
                  ${isDragging ? 'bg-primary text-white scale-110' : 'bg-primary/10 text-primary group-hover:scale-110 group-hover:bg-primary group-hover:text-white'}`}>
                                    <span className="material-symbols-outlined text-3xl">cloud_upload</span>
                                </div>
                                <p className="text-[15px] font-semibold text-slate-700 dark:text-slate-300 mb-1">
                                    {isDragging ? 'Thả CV vào đây' : 'Kéo thả CV vào đây'}
                                </p>
                                <p className="text-xs text-slate-500 max-w-[200px] leading-relaxed">Hỗ trợ PDF, DOC, DOCX. Tối đa 5MB</p>
                            </>
                        )}
                    </div>
                    {selectedFile && (
                        <button
                            className="w-full py-2.5 bg-primary text-white rounded-lg text-sm font-medium hover:bg-blue-600 transition-colors flex items-center justify-center gap-2"
                            onClick={() => {
                                onSendCV(selectedFile);
                                setSelectedFile(null); // Clear after send
                            }}
                        >
                            <span className="material-symbols-outlined text-[18px]">send</span>
                            Gửi CV
                        </button>
                    )}
                </div>

                {/* Quick Search Section */}
                <div className="space-y-4">
                    <h3 className="text-xs font-bold text-slate-500 uppercase tracking-widest pl-1">Tìm kiếm nhanh</h3>

                    <div className="flex flex-col gap-2.5">
                        <button
                            onClick={() => onQuickSearch("Tôi muốn tìm việc liên quan đến thực tập sinh ngân hàng")}
                            className="w-full text-left px-4 py-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 hover:bg-slate-100 dark:hover:bg-slate-800 border border-transparent hover:border-slate-200 dark:hover:border-slate-700 text-sm text-slate-700 dark:text-slate-300 font-medium transition-all shadow-sm hover:shadow-md flex items-center justify-between group">
                            Thực tập sinh ngân hàng
                            <span className="material-symbols-outlined text-[18px] text-slate-400 group-hover:text-primary transition-colors">arrow_forward_ios</span>
                        </button>
                        <button
                            onClick={() => onQuickSearch("Tìm giúp tôi các việc làm IT trong khối tài chính")}
                            className="w-full text-left px-4 py-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 hover:bg-slate-100 dark:hover:bg-slate-800 border border-transparent hover:border-slate-200 dark:hover:border-slate-700 text-sm text-slate-700 dark:text-slate-300 font-medium transition-all shadow-sm hover:shadow-md flex items-center justify-between group">
                            Việc làm IT khối tài chính
                            <span className="material-symbols-outlined text-[18px] text-slate-400 group-hover:text-primary transition-colors">arrow_forward_ios</span>
                        </button>
                        <button
                            onClick={() => onQuickSearch("Phân tích kỹ năng cần thiết cho Chuyên viên phân tích dữ liệu")}
                            className="w-full text-left px-4 py-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 hover:bg-slate-100 dark:hover:bg-slate-800 border border-transparent hover:border-slate-200 dark:hover:border-slate-700 text-sm text-slate-700 dark:text-slate-300 font-medium transition-all shadow-sm hover:shadow-md flex items-center justify-between group">
                            Chuyên viên phân tích dữ liệu
                            <span className="material-symbols-outlined text-[18px] text-slate-400 group-hover:text-primary transition-colors">arrow_forward_ios</span>
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
}
