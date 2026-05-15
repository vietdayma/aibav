import React, { useState, useEffect } from "react";
import adminApi from "../apis/adminApi";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faCog, faServer, faKey, faBell, faShieldHalved,
  faDatabase, faFloppyDisk, faRotateRight, faTriangleExclamation,
  faCheck, faLink, faPalette, faChevronRight,
  faRobot, faPaperPlane, faEnvelope,
} from "@fortawesome/free-solid-svg-icons";

// ── Types ─────────────────────────────────────────────────────────────────────
type TabKey = "system" | "api" | "notifications" | "security" | "backup";

interface TabDef {
  key: TabKey;
  label: string;
  icon: any;
  desc: string;
}

const TABS: TabDef[] = [
  { key: "system",        label: "Hệ thống",     icon: faServer,       desc: "Cấu hình chung và giao diện" },
  { key: "api",           label: "API & Tích hợp", icon: faKey,         desc: "Quản lý API keys và webhooks" },
  { key: "notifications", label: "Thông báo",    icon: faBell,          desc: "Cấu hình email, Telegram bot" },
  { key: "security",      label: "Bảo mật",      icon: faShieldHalved,  desc: "JWT, RBAC, session timeout" },
  { key: "backup",        label: "Sao lưu",      icon: faDatabase,      desc: "Backup dữ liệu và ChromaDB" },
];

// ── Helpers ───────────────────────────────────────────────────────────────────
const SectionCard: React.FC<{ title: string; icon: any; children: React.ReactNode; badge?: string }> = ({
  title, icon, children, badge,
}) => (
  <div
    className="bg-white rounded-2xl mb-5 overflow-hidden"
    style={{ border: "1px solid #e2e8f0", boxShadow: "0 1px 4px rgba(0,0,0,0.06)" }}
  >
    <div
      className="flex items-center gap-3 px-6 py-4 border-b"
      style={{ borderColor: "#f1f5f9", background: "#fafbfc" }}
    >
      <div
        className="w-8 h-8 rounded-lg flex items-center justify-center"
        style={{ background: "linear-gradient(135deg,#0891b2,#7c3aed)" }}
      >
        <FontAwesomeIcon icon={icon} className="text-white text-xs" />
      </div>
      <span className="font-bold text-slate-700 text-sm">{title}</span>
      {badge && (
        <span
          className="ml-auto text-xs font-semibold px-2 py-0.5 rounded-full"
          style={{ background: "#dcfce7", color: "#166534" }}
        >
          {badge}
        </span>
      )}
    </div>
    <div className="px-6 py-5">{children}</div>
  </div>
);

const SettingRow: React.FC<{
  label: string; desc?: string; children: React.ReactNode;
}> = ({ label, desc, children }) => (
  <div className="flex items-center justify-between py-3 border-b last:border-0" style={{ borderColor: "#f1f5f9" }}>
    <div className="min-w-0 mr-6">
      <div className="text-sm font-semibold text-slate-700">{label}</div>
      {desc && <div className="text-xs text-slate-400 mt-0.5">{desc}</div>}
    </div>
    <div className="flex-shrink-0">{children}</div>
  </div>
);

const TextInput: React.FC<{
  value: string; onChange: (v: string) => void; placeholder?: string;
  type?: string; mono?: boolean; disabled?: boolean;
}> = ({ value, onChange, placeholder, type = "text", mono, disabled }) => (
  <input
    type={type}
    value={value}
    disabled={disabled}
    onChange={(e) => onChange(e.target.value)}
    placeholder={placeholder}
    className="px-3 py-2 text-sm rounded-xl outline-none transition-all w-64"
    style={{
      border: "1.5px solid #e2e8f0",
      color: "#334155",
      fontFamily: mono ? "monospace" : "inherit",
      background: disabled ? "#f8fafc" : "#fff",
    }}
    onFocus={(e) => { if (!disabled) e.target.style.borderColor = "#0891b2"; }}
    onBlur={(e) => { e.target.style.borderColor = "#e2e8f0"; }}
  />
);

const Toggle: React.FC<{ value: boolean; onChange: (v: boolean) => void }> = ({ value, onChange }) => (
  <button
    onClick={() => onChange(!value)}
    className="relative w-11 h-6 rounded-full transition-all flex-shrink-0"
    style={{ background: value ? "#0891b2" : "#e2e8f0" }}
  >
    <div
      className="absolute top-0.5 w-5 h-5 rounded-full bg-white shadow transition-all"
      style={{ left: value ? "calc(100% - 22px)" : "2px" }}
    />
  </button>
);

// ── Tab: System ────────────────────────────────────────────────────────────────
const SystemTab: React.FC = () => {
  const [siteName,  setSiteName]  = useState("");
  const [port,      setPort]      = useState("");
  const [env,       setEnv]       = useState("");
  const [debug,     setDebug]     = useState(false);
  const [lang,      setLang]      = useState("vi");
  const [saved,     setSaved]     = useState(false);
  const [loading,   setLoading]   = useState(true);

  useEffect(() => {
    adminApi.getSettings().then(cfg => {
      setSiteName(cfg.project_name || "BAV Assistant");
      setPort(String(cfg.port || "8000"));
      setEnv(cfg.environment || "production");
    }).catch(() => {
      setSiteName("BAV Assistant");
      setPort("8000");
      setEnv("production");
    }).finally(() => setLoading(false));
  }, []);

  const handleSave = async () => {
    try {
      await adminApi.updateSettings({ project_name: siteName, environment: env });
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } catch {
      setSaved(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-4">
        {[1,2,3].map(i => (
          <div key={i} className="bg-white rounded-2xl p-5" style={{ border: "1px solid #e2e8f0" }}>
            <div className="animate-pulse h-4 bg-slate-200 rounded w-1/3 mb-3" />
            <div className="animate-pulse h-10 bg-slate-200 rounded" />
          </div>
        ))}
      </div>
    );
  }

  return (
    <>
      <SectionCard title="Thông tin ứng dụng" icon={faCog}>
        <SettingRow label="Tên hệ thống" desc="Tên ứng dụng (từ server config)">
          <TextInput value={siteName} onChange={setSiteName} placeholder="BAV Assistant" />
        </SettingRow>
        <SettingRow label="Environment" desc="Môi trường triển khai">
          <select
            value={env}
            onChange={(e) => setEnv(e.target.value)}
            className="px-3 py-2 text-sm rounded-xl outline-none"
            style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
          >
            <option value="development">Development</option>
            <option value="production">Production</option>
          </select>
        </SettingRow>
        <SettingRow label="Debug Mode" desc="Bật log chi tiết cho developer">
          <Toggle value={debug} onChange={setDebug} />
        </SettingRow>
      </SectionCard>

      <SectionCard title="Giao diện & Ngôn ngữ" icon={faPalette}>
        <SettingRow label="Ngôn ngữ mặc định" desc="Ngôn ngữ giao diện Admin">
          <select
            value={lang}
            onChange={(e) => setLang(e.target.value)}
            className="px-3 py-2 text-sm rounded-xl outline-none"
            style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
          >
            <option value="vi">🇻🇳 Tiếng Việt</option>
            <option value="en">🇬🇧 English</option>
          </select>
        </SettingRow>
      </SectionCard>

      {/* Info cards — real values from server */}
      <div className="grid grid-cols-3 gap-4 mb-5">
        {[
          { label: "Phiên bản", value: "v5.0.0",      color: "#0891b2" },
          { label: "Environment", value: env || "—",  color: "#16a34a" },
          { label: "API Port",  value: port || "8000", color: "#7c3aed" },
        ].map((info) => (
          <div key={info.label}
            className="bg-white rounded-2xl px-5 py-4 text-center"
            style={{ border: "1px solid #e2e8f0" }}
          >
            <div className="text-xs text-slate-400 mb-1">{info.label}</div>
            <div className="font-bold text-lg" style={{ color: info.color }}>{info.value}</div>
          </div>
        ))}
      </div>

      <button
        onClick={handleSave}
        className="flex items-center gap-2 px-5 py-2.5 rounded-xl text-white text-sm font-bold transition-all"
        style={{ background: saved ? "#16a34a" : "linear-gradient(135deg,#0891b2,#0284c7)" }}
      >
        <FontAwesomeIcon icon={saved ? faCheck : faFloppyDisk} />
        {saved ? "Đã lưu!" : "Lưu cài đặt"}
      </button>
    </>
  );
};

// ── Tab: API Keys ─────────────────────────────────────────────────────────────
const ApiTab: React.FC = () => {
  const [openaiKey,     setOpenaiKey]     = useState("sk-••••••••••••••••••••••");
  const [tavilyKey,     setTavilyKey]     = useState("tvly-••••••••••••••••");
  const [firecrawlKey,  setFirecrawlKey]  = useState("fc-••••••••••••••••");
  const [n8nUrl,        setN8nUrl]        = useState("");
  const [minioEndpoint, setMinioEndpoint] = useState("");
  const [chromaHost,    setChromaHost]    = useState("");
  const [chromaPort,    setChromaPort]    = useState("");
  const [saved,         setSaved]         = useState(false);

  // Load real infrastructure values from server
  useEffect(() => {
    adminApi.getSettings().then(cfg => {
      setMinioEndpoint(cfg.minio_endpoint || "localhost:9005");
      setChromaHost(String(cfg.chroma_host || "localhost"));
      setChromaPort(String(cfg.chroma_port || "8005"));
    }).catch(() => {
      setMinioEndpoint("localhost:9005");
      setChromaHost("localhost");
      setChromaPort("8005");
    });
  }, []);

  const handleSave = async () => {
    try {
      await adminApi.updateSettings({
        minio_endpoint: minioEndpoint,
        chroma_host: chromaHost,
        chroma_port: Number(chromaPort),
        n8n_webhook_url: n8nUrl,
      });
      setSaved(true);
      setTimeout(() => setSaved(false), 2500);
    } catch { setSaved(false); }
  };

  return (
    <>
      <SectionCard title="AI Provider Keys" icon={faRobot} badge="Encrypted">
        <SettingRow label="OpenAI API Key" desc="Dùng cho GPT-4o-mini (tất cả agents)">
          <TextInput value={openaiKey} onChange={setOpenaiKey} placeholder="sk-..." mono />
        </SettingRow>
        <SettingRow label="Tavily API Key" desc="Web search cho Research & Job Agent">
          <TextInput value={tavilyKey} onChange={setTavilyKey} placeholder="tvly-..." mono />
        </SettingRow>
        <SettingRow label="Firecrawl API Key" desc="Scraping nâng cao cho Job Agent">
          <TextInput value={firecrawlKey} onChange={setFirecrawlKey} placeholder="fc-..." mono />
        </SettingRow>
      </SectionCard>

      <SectionCard title="Infrastructure Endpoints" icon={faLink}>
        <SettingRow label="n8n Webhook URL" desc="Webhook nhận JD tuyển dụng từ n8n">
          <TextInput value={n8nUrl} onChange={setN8nUrl} placeholder="https://..." mono />
        </SettingRow>
        <SettingRow label="MinIO Endpoint" desc="Object storage cho banner, CV, PDF">
          <TextInput value={minioEndpoint} onChange={setMinioEndpoint} mono />
        </SettingRow>
        <SettingRow label="ChromaDB Host" desc="Vector database host">
          <TextInput value={chromaHost} onChange={setChromaHost} mono />
        </SettingRow>
        <SettingRow label="ChromaDB Port" desc="Vector database port">
          <TextInput value={chromaPort} onChange={setChromaPort} mono />
        </SettingRow>
      </SectionCard>

      <div
        className="flex items-start gap-3 p-4 rounded-xl mb-5"
        style={{ background: "#fefce8", border: "1px solid #fde68a" }}
      >
        <FontAwesomeIcon icon={faTriangleExclamation} style={{ color: "#d97706", marginTop: 2 }} />
        <div className="text-sm text-amber-800">
          Các API key được mã hóa trước khi lưu vào database. Không bao giờ commit file <code className="bg-amber-100 px-1 rounded">.env</code> lên Git.
        </div>
      </div>

      <button
        onClick={handleSave}
        className="flex items-center gap-2 px-5 py-2.5 rounded-xl text-white text-sm font-bold transition-all hover:opacity-90"
        style={{ background: saved ? "#16a34a" : "linear-gradient(135deg,#0891b2,#0284c7)" }}
      >
        <FontAwesomeIcon icon={saved ? faCheck : faFloppyDisk} />
        {saved ? "Đã lưu!" : "Lưu API Keys"}
      </button>
    </>
  );
};

// ── Tab: Notifications ────────────────────────────────────────────────────────
const NotificationsTab: React.FC = () => {
  const [telegramEnabled, setTelegramEnabled] = useState(true);
  const [telegramToken, setTelegramToken] = useState("123456:AAF...");
  const [telegramChatId, setTelegramChatId] = useState("-100123456789");
  const [emailEnabled, setEmailEnabled] = useState(false);
  const [emailSender, setEmailSender] = useState("noreply@hvnh.edu.vn");
  const [alertCost, setAlertCost] = useState(true);
  const [alertError, setAlertError] = useState(true);
  const [alertNewDoc, setAlertNewDoc] = useState(true);

  return (
    <>
      <SectionCard title="Telegram Bot" icon={faPaperPlane}>
        <SettingRow label="Bật Telegram" desc="Nhận thông báo qua Telegram bot">
          <Toggle value={telegramEnabled} onChange={setTelegramEnabled} />
        </SettingRow>
        {telegramEnabled && (
          <>
            <SettingRow label="Bot Token" desc="Token từ @BotFather">
              <TextInput value={telegramToken} onChange={setTelegramToken} mono />
            </SettingRow>
            <SettingRow label="Chat ID" desc="ID nhóm hoặc kênh nhận thông báo">
              <TextInput value={telegramChatId} onChange={setTelegramChatId} mono />
            </SettingRow>
          </>
        )}
      </SectionCard>

      <SectionCard title="Email SMTP" icon={faEnvelope}>
        <SettingRow label="Bật Email" desc="Gửi thông báo qua email">
          <Toggle value={emailEnabled} onChange={setEmailEnabled} />
        </SettingRow>
        {emailEnabled && (
          <SettingRow label="Email gửi" desc="Địa chỉ email người gửi">
            <TextInput value={emailSender} onChange={setEmailSender} type="email" />
          </SettingRow>
        )}
      </SectionCard>

      <SectionCard title="Loại cảnh báo" icon={faBell}>
        <SettingRow label="Cảnh báo chi phí" desc="Khi cost API vượt ngưỡng $5/ngày">
          <Toggle value={alertCost} onChange={setAlertCost} />
        </SettingRow>
        <SettingRow label="Cảnh báo lỗi Agent" desc="Khi Agent lỗi liên tiếp > 3 lần">
          <Toggle value={alertError} onChange={setAlertError} />
        </SettingRow>
        <SettingRow label="Văn bản mới (n8n)" desc="Khi crawl được văn bản mới từ HVNH">
          <Toggle value={alertNewDoc} onChange={setAlertNewDoc} />
        </SettingRow>
      </SectionCard>

      <button
        className="flex items-center gap-2 px-5 py-2.5 rounded-xl text-white text-sm font-bold transition-all hover:opacity-90"
        style={{ background: "linear-gradient(135deg,#0891b2,#0284c7)" }}
      >
        <FontAwesomeIcon icon={faFloppyDisk} />
        Lưu cấu hình thông báo
      </button>
    </>
  );
};

// ── Tab: Security ─────────────────────────────────────────────────────────────
const SecurityTab: React.FC = () => {
  const [sessionTimeout, setSessionTimeout] = useState("60");
  const [jwtExpiry, setJwtExpiry] = useState("24");
  const [rbacStrict, setRbacStrict] = useState(true);
  const [rateLimitEnabled, setRateLimitEnabled] = useState(true);
  const [rateLimitRpm, setRateLimitRpm] = useState("60");
  const [mfaEnabled, setMfaEnabled] = useState(false);

  return (
    <>
      <SectionCard title="Xác thực & Phiên đăng nhập" icon={faShieldHalved} badge="Quan trọng">
        <SettingRow label="JWT Token Expiry (giờ)" desc="Thời gian sống của access token">
          <TextInput value={jwtExpiry} onChange={setJwtExpiry} type="number" mono />
        </SettingRow>
        <SettingRow label="Session Timeout (phút)" desc="Tự đăng xuất khi không hoạt động">
          <TextInput value={sessionTimeout} onChange={setSessionTimeout} type="number" mono />
        </SettingRow>
        <SettingRow label="Xác thực 2 bước (MFA)" desc="Yêu cầu OTP khi đăng nhập Admin">
          <Toggle value={mfaEnabled} onChange={setMfaEnabled} />
        </SettingRow>
      </SectionCard>

      <SectionCard title="Phân quyền & Rate Limiting" icon={faShieldHalved}>
        <SettingRow label="RBAC Strict Mode" desc="Chặn tất cả endpoint nếu thiếu quyền">
          <Toggle value={rbacStrict} onChange={setRbacStrict} />
        </SettingRow>
        <SettingRow label="Rate Limiting" desc="Giới hạn số request để chống spam">
          <Toggle value={rateLimitEnabled} onChange={setRateLimitEnabled} />
        </SettingRow>
        {rateLimitEnabled && (
          <SettingRow label="Giới hạn (request/phút)" desc="Số request tối đa mỗi IP/phút">
            <TextInput value={rateLimitRpm} onChange={setRateLimitRpm} type="number" mono />
          </SettingRow>
        )}
      </SectionCard>

      <div
        className="grid grid-cols-2 gap-4 mb-5"
      >
        {[
          { label: "Đổi mật khẩu Admin", color: "#0891b2", icon: faKey },
          { label: "Xem nhật ký truy cập", color: "#7c3aed", icon: faShieldHalved },
        ].map((action) => (
          <button
            key={action.label}
            className="flex items-center gap-3 p-4 rounded-2xl text-sm font-semibold text-left transition-all hover:opacity-90"
            style={{ background: action.color, color: "#fff" }}
          >
            <FontAwesomeIcon icon={action.icon} className="text-lg opacity-80" />
            {action.label}
            <FontAwesomeIcon icon={faChevronRight} className="ml-auto text-xs opacity-60" />
          </button>
        ))}
      </div>

      <button
        className="flex items-center gap-2 px-5 py-2.5 rounded-xl text-white text-sm font-bold transition-all hover:opacity-90"
        style={{ background: "linear-gradient(135deg,#0891b2,#0284c7)" }}
      >
        <FontAwesomeIcon icon={faFloppyDisk} />
        Lưu cài đặt bảo mật
      </button>
    </>
  );
};

// ── Tab: Backup ────────────────────────────────────────────────────────────────
const BackupTab: React.FC = () => {
  const [autoBackup, setAutoBackup] = useState(true);
  const [backupInterval, setBackupInterval] = useState("daily");

  const BACKUP_ITEMS = [
    { label: "PostgreSQL Database",   size: "12.4 MB", date: "2026-03-18 06:00", status: "ok" },
    { label: "ChromaDB Vector Store", size: "234 MB",  date: "2026-03-18 06:00", status: "ok" },
    { label: "MinIO Objects",         size: "1.2 GB",  date: "2026-03-17 06:00", status: "warn" },
  ];

  return (
    <>
      <SectionCard title="Cấu hình tự động sao lưu" icon={faDatabase}>
        <SettingRow label="Tự động sao lưu" desc="Tự động backup theo lịch định sẵn">
          <Toggle value={autoBackup} onChange={setAutoBackup} />
        </SettingRow>
        {autoBackup && (
          <SettingRow label="Chu kỳ sao lưu" desc="Tần suất sao lưu tự động">
            <select
              value={backupInterval}
              onChange={(e) => setBackupInterval(e.target.value)}
              className="px-3 py-2 text-sm rounded-xl outline-none"
              style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
            >
              <option value="hourly">Mỗi giờ</option>
              <option value="daily">Hàng ngày (06:00)</option>
              <option value="weekly">Hàng tuần</option>
            </select>
          </SettingRow>
        )}
      </SectionCard>

      <SectionCard title="Trạng thái sao lưu gần nhất" icon={faDatabase}>
        <div className="space-y-3">
          {BACKUP_ITEMS.map((item) => (
            <div
              key={item.label}
              className="flex items-center justify-between p-3 rounded-xl"
              style={{ background: "#f8fafc", border: "1px solid #e2e8f0" }}
            >
              <div>
                <div className="text-sm font-semibold text-slate-700">{item.label}</div>
                <div className="text-xs text-slate-400">{item.date} · {item.size}</div>
              </div>
              <span
                className="text-xs font-semibold px-2.5 py-1 rounded-full"
                style={{
                  background: item.status === "ok" ? "#dcfce7" : "#fef9c3",
                  color: item.status === "ok" ? "#166534" : "#854d0e",
                }}
              >
                {item.status === "ok" ? "✅ Hoàn thành" : "⚠️ Lỗi nhỏ"}
              </span>
            </div>
          ))}
        </div>
      </SectionCard>

      <div className="flex gap-3">
        <button
          className="flex items-center gap-2 px-5 py-2.5 rounded-xl text-white text-sm font-bold transition-all hover:opacity-90"
          style={{ background: "linear-gradient(135deg,#0891b2,#0284c7)" }}
        >
          <FontAwesomeIcon icon={faDatabase} />
          Sao lưu ngay
        </button>
        <button
          className="flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-bold transition-all hover:opacity-90"
          style={{ background: "#f1f5f9", color: "#475569", border: "1px solid #e2e8f0" }}
        >
          <FontAwesomeIcon icon={faRotateRight} />
          Khôi phục
        </button>
      </div>
    </>
  );
};

// ── Root Settings Page ─────────────────────────────────────────────────────────
const Settings: React.FC = () => {
  const [activeTab, setActiveTab] = useState<TabKey>("system");
  const active = TABS.find((t) => t.key === activeTab)!;

  const renderContent = () => {
    switch (activeTab) {
      case "system":        return <SystemTab />;
      case "api":           return <ApiTab />;
      case "notifications": return <NotificationsTab />;
      case "security":      return <SecurityTab />;
      case "backup":        return <BackupTab />;
    }
  };

  return (
    <div className="p-6 min-h-screen" style={{ background: "#f0f2f5" }}>
      {/* ── Page Header ── */}
      <div className="flex items-center gap-3 mb-6">
        <div
          className="w-10 h-10 rounded-xl flex items-center justify-center"
          style={{ background: "linear-gradient(135deg,#0891b2,#7c3aed)" }}
        >
          <FontAwesomeIcon icon={faCog} className="text-white" />
        </div>
        <div>
          <h1 className="text-xl font-bold text-slate-800">Cài đặt hệ thống</h1>
          <p className="text-xs text-slate-500">Cấu hình ứng dụng, API keys và bảo mật</p>
        </div>
      </div>

      <div className="flex gap-6">
        {/* ── Left Sidebar Tabs ── */}
        <div className="flex-shrink-0 w-56">
          <div
            className="bg-white rounded-2xl overflow-hidden sticky top-6"
            style={{ border: "1px solid #e2e8f0", boxShadow: "0 1px 4px rgba(0,0,0,0.06)" }}
          >
            {TABS.map((tab) => {
              const isActive = activeTab === tab.key;
              return (
                <button
                  key={tab.key}
                  onClick={() => setActiveTab(tab.key)}
                  className="w-full text-left px-4 py-3.5 flex items-center gap-3 transition-all border-b last:border-0"
                  style={{
                    borderColor: "#f1f5f9",
                    background: isActive ? "linear-gradient(135deg,rgba(8,145,178,0.08),rgba(124,58,237,0.05))" : "transparent",
                    borderLeft: isActive ? "3px solid #0891b2" : "3px solid transparent",
                  }}
                >
                  <div
                    className="w-7 h-7 rounded-lg flex items-center justify-center flex-shrink-0"
                    style={{ background: isActive ? "linear-gradient(135deg,#0891b2,#7c3aed)" : "#f1f5f9" }}
                  >
                    <FontAwesomeIcon
                      icon={tab.icon}
                      style={{ color: isActive ? "#fff" : "#64748b", fontSize: "0.7rem" }}
                    />
                  </div>
                  <div className="min-w-0">
                    <div
                      className="text-xs font-semibold truncate"
                      style={{ color: isActive ? "#0891b2" : "#475569" }}
                    >
                      {tab.label}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* ── Right Content ── */}
        <div className="flex-1 min-w-0">
          {/* Active tab breadcrumb */}
          <div className="flex items-center gap-2 mb-4">
            <span className="text-xs text-slate-400">Cài đặt</span>
            <FontAwesomeIcon icon={faChevronRight} className="text-slate-300" style={{ fontSize: "0.6rem" }} />
            <span className="text-xs font-semibold text-slate-600">{active.label}</span>
            <span className="text-xs text-slate-400 ml-1">— {active.desc}</span>
          </div>

          {renderContent()}
        </div>
      </div>
    </div>
  );
};

export default Settings;
