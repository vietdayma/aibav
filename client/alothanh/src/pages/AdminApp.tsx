import React, { useState, useRef, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import logohvnh from "../assets/logohvnh.png";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faChartPie,
  faUsers,
  faCalendarAlt,
  faRobot,
  faCog,
  faQuestionCircle,
  faSignOutAlt,
  faBell,
  faCheckCircle,
  faTriangleExclamation,
  faInfoCircle,
} from "@fortawesome/free-solid-svg-icons";
import Overview from "../admincomponents/Overview";
import UserManagement from "../admincomponents/UserManagement";
import EventsManagement from "../admincomponents/EventsManagement";
import AgentMonitor from "../admincomponents/AgentMonitor";
import Settings from "../admincomponents/Settings";
import adminApi from "../apis/adminApi";

const MENU = [
  { key: "overview", label: "Trang tổng quan", icon: faChartPie },
  { key: "user", label: "Quản lý người dùng", icon: faUsers },
  { key: "events", label: "Học bổng & Sự kiện", icon: faCalendarAlt },
  { key: "agents", label: "Quản lý Agent", icon: faRobot },
  { key: "settings", label: "Cài đặt", icon: faCog },
];

const AdminApp: React.FC = () => {
  const [selected, setSelected] = useState("user");
  const navigate = useNavigate();
  const adminEmail = localStorage.getItem("auth_email") || "admin@hvnh.edu.vn";
  const adminName = localStorage.getItem("auth_name") || adminEmail.split("@")[0] || "Admin";

  // Notification bell state
  const [bellOpen, setBellOpen] = useState(false);
  const [bellRead, setBellRead] = useState(false);
  const [overview, setOverview] = useState<any>(null);
  const bellRef = useRef<HTMLDivElement>(null);

  // Load real overview data for notifications
  useEffect(() => {
    adminApi.getOverview().then(setOverview).catch(() => {});
  }, []);

  // Close bell when clicking outside
  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (bellRef.current && !bellRef.current.contains(e.target as Node)) {
        setBellOpen(false);
      }
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, []);

  const handleBellClick = () => {
    setBellOpen(o => !o);
    setBellRead(true);
  };

  const handleLogout = () => {
    localStorage.removeItem("auth_role");
    localStorage.removeItem("auth_email");
    localStorage.removeItem("auth_token");
    navigate("/login");
  };

  return (
    <div className="min-h-screen flex flex-col" style={{ fontFamily: "'Manrope', sans-serif", background: "#f0f2f5" }}>
      {/* ── Top Header ── */}
      <header
        className="h-14 flex items-center justify-between px-6 z-30 fixed w-full top-0"
        style={{ background: "#0f172a", borderBottom: "1px solid #1e293b" }}
      >
        {/* Logo */}
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg flex items-center justify-center overflow-hidden bg-white p-0.5">
            <img src={logohvnh} alt="HVNH Logo" className="w-full h-full object-contain" />
          </div>
          <span className="text-white font-bold text-base tracking-wide">
            Hệ thống Quản trị BAV
          </span>
        </div>

        {/* Right actions */}
        <div className="flex items-center gap-4">
          {/* Bell Notification */}
          <div ref={bellRef} className="relative">
            <button
              onClick={handleBellClick}
              className="relative text-slate-400 hover:text-white transition-colors p-1"
              title="Thông báo hệ thống"
            >
              <FontAwesomeIcon icon={faBell} />
              {!bellRead && (
                <span
                  className="absolute -top-1 -right-1 w-4 h-4 rounded-full text-white flex items-center justify-center"
                  style={{ background: "#dc2626", fontSize: "10px" }}
                >
                  3
                </span>
              )}
            </button>

            {bellOpen && (
              <div
                className="absolute right-0 top-10 z-50 rounded-2xl shadow-2xl overflow-hidden"
                style={{ width: 340, background: "#fff", border: "1px solid #e2e8f0" }}
              >
                <div className="px-4 py-3 border-b" style={{ borderColor: "#f1f5f9" }}>
                  <div className="font-bold text-slate-800 text-sm">Thông báo hệ thống</div>
                  <div className="text-xs text-slate-400">Cập nhật lúc {new Date().toLocaleTimeString("vi-VN")}</div>
                </div>
                <div className="divide-y divide-slate-100">
                  {/* Notification 1: User count */}
                  <div className="px-4 py-3 flex items-start gap-3 hover:bg-slate-50 cursor-pointer">
                    <div className="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0" style={{ background: "#eff6ff" }}>
                      <FontAwesomeIcon icon={faInfoCircle} style={{ color: "#3b82f6", fontSize: "0.85rem" }} />
                    </div>
                    <div>
                      <div className="text-sm font-semibold text-slate-700">Tổng người dùng hệ thống</div>
                      <div className="text-xs text-slate-500">
                        {overview ? `${overview.users?.total || 0} tài khoản · ${overview.users?.students || 0} sinh viên · ${overview.users?.admins || 0} admin` : "Đang tải..."}
                      </div>
                    </div>
                  </div>
                  {/* Notification 2: Conversations */}
                  <div className="px-4 py-3 flex items-start gap-3 hover:bg-slate-50 cursor-pointer">
                    <div className="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0" style={{ background: "#f0fdf4" }}>
                      <FontAwesomeIcon icon={faCheckCircle} style={{ color: "#16a34a", fontSize: "0.85rem" }} />
                    </div>
                    <div>
                      <div className="text-sm font-semibold text-slate-700">Hội thoại hệ thống</div>
                      <div className="text-xs text-slate-500">
                        {overview ? `${overview.conversations?.total || 0} tổng · ${overview.conversations?.messages_today || 0} tin nhắn hôm nay` : "Đang tải..."}
                      </div>
                    </div>
                  </div>
                  {/* Notification 3: System alert */}
                  <div className="px-4 py-3 flex items-start gap-3 hover:bg-slate-50 cursor-pointer">
                    <div className="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0" style={{ background: "#fefce8" }}>
                      <FontAwesomeIcon icon={faTriangleExclamation} style={{ color: "#d97706", fontSize: "0.85rem" }} />
                    </div>
                    <div>
                      <div className="text-sm font-semibold text-slate-700">Hệ thống đang hoạt động</div>
                      <div className="text-xs text-slate-500">Backend · ChromaDB · PostgreSQL · MinIO — Online</div>
                    </div>
                  </div>
                </div>
                <div className="px-4 py-2.5 border-t text-center" style={{ borderColor: "#f1f5f9" }}>
                  <button
                    onClick={() => { setSelected("overview"); setBellOpen(false); }}
                    className="text-xs font-semibold" style={{ color: "#0891b2" }}
                  >
                    Xem tổng quan hệ thống →
                  </button>
                </div>
              </div>
            )}
          </div>
          <div className="flex items-center gap-2">
            <div
              className="w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-bold"
              style={{ background: "linear-gradient(135deg, #0891b2, #0284c7)" }}
            >
              A
            </div>
            <div className="text-right hidden sm:block">
              <div className="text-white text-xs font-semibold">Quản trị viên</div>
              <div className="text-slate-400 text-xs">{adminEmail}</div>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="text-slate-400 hover:text-red-400 transition-colors ml-2"
            title="Đăng xuất"
          >
            <FontAwesomeIcon icon={faSignOutAlt} />
          </button>
        </div>
      </header>

      <div className="flex flex-1 pt-14">
        {/* ── Sidebar ── */}
        <aside
          className="w-60 fixed top-14 bottom-0 left-0 flex flex-col z-20"
          style={{ background: "#1a2035", borderRight: "1px solid #253047" }}
        >
          {/* Brand area */}
          <div className="px-5 py-5 border-b" style={{ borderColor: "#253047" }}>
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl flex items-center justify-center overflow-hidden bg-white p-1">
                <img src={logohvnh} alt="HVNH Logo" className="w-full h-full object-contain" />
              </div>
              <div>
                <div className="text-white font-bold text-sm">HVNH Admin</div>
                <div className="text-slate-400 text-xs">Học viện Ngân hàng</div>
              </div>
            </div>
          </div>

          {/* Nav items */}
          <nav className="flex-1 px-3 py-4 overflow-y-auto">
            <div className="text-slate-500 text-xs font-semibold px-3 mb-3 uppercase tracking-wider">
              Điều hướng
            </div>
            <ul className="space-y-1">
              {MENU.map((item) => {
                const isActive = selected === item.key;
                return (
                  <li key={item.key}>
                    <button
                      className="w-full text-left px-3 py-2.5 rounded-xl flex items-center gap-3 transition-all text-sm font-medium"
                      style={{
                        background: isActive ? "rgba(8,145,178,0.15)" : "transparent",
                        color: isActive ? "#22d3ee" : "#94a3b8",
                        borderLeft: isActive ? "3px solid #0891b2" : "3px solid transparent",
                      }}
                      onClick={() => setSelected(item.key)}
                      onMouseEnter={(e) => {
                        if (!isActive) (e.currentTarget as HTMLElement).style.background = "rgba(255,255,255,0.05)";
                      }}
                      onMouseLeave={(e) => {
                        if (!isActive) (e.currentTarget as HTMLElement).style.background = "transparent";
                      }}
                    >
                      <FontAwesomeIcon
                        icon={item.icon}
                        className="w-4 text-center"
                        style={{ color: isActive ? "#0891b2" : "#64748b" }}
                      />
                      {item.label}
                    </button>
                  </li>
                );
              })}
            </ul>
          </nav>

          {/* Footer */}
          <div className="px-3 py-4 border-t" style={{ borderColor: "#253047" }}>
            <button
              className="w-full text-left px-3 py-2.5 rounded-xl flex items-center gap-3 text-sm font-medium text-slate-400 hover:text-slate-200 transition-colors"
              style={{ color: "#64748b" }}
            >
              <FontAwesomeIcon icon={faQuestionCircle} className="w-4" />
              Hỗ trợ hệ thống
            </button>
          </div>
        </aside>

        {/* ── Main Content ── */}
        <main className="flex-1 ml-60 overflow-y-auto" style={{ minHeight: "calc(100vh - 56px)" }}>
          {selected === "overview" && <Overview />}
          {selected === "user" && <UserManagement />}
          {selected === "events" && <EventsManagement />}
          {selected === "agents" && <AgentMonitor />}
          {selected === "settings" && <Settings />}
        </main>
      </div>
    </div>
  );
};

export default AdminApp;