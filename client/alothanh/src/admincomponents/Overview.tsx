import React, { useState, useEffect, useCallback } from "react";
import { AreaChart, Area, XAxis, YAxis, Tooltip as RechartsTooltip, ResponsiveContainer, PieChart, Pie, Cell } from "recharts";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faUsers, faComments, faRobot, faChartLine,
  faCircle, faRotateRight, faTriangleExclamation,
  faGraduationCap, faBriefcase, faBookOpen,
  faScaleBalanced, faSearch, faFileLines, faCalendarAlt
} from "@fortawesome/free-solid-svg-icons";
import adminApi, { OverviewStats, ServiceHealth, PipelineHealth } from "../apis/adminApi";

// ── Agent icon mapping ───────────────── faCalendarAlt───────────────────────────────────────
const AGENT_ICON_MAP: Record<string, { name: string; icon: any; color: string }> = {
  job: { name: "Agent Tư vấn Việc làm", icon: faBriefcase, color: "#0891b2" },
  regulation: { name: "Agent Quy chế Đào tạo", icon: faScaleBalanced, color: "#7c3aed" },
  it_study: { name: "Agent Học tập CNTT", icon: faBookOpen, color: "#16a34a" },
  research: { name: "Agent Nghiên cứu Khoa học", icon: faSearch, color: "#ea580c" },
  scholarship: { name: "Agent Tư vấn Học bổng", icon: faGraduationCap, color: "#db2777" },
  hocbong: { name: "Agent Tư vấn Học bổng", icon: faGraduationCap, color: "#db2777" },
  plagiarism: { name: "Agent Kiểm tra Đạo văn", icon: faFileLines, color: "#d97706" },
  administrative: { name: "Agent Hành chính", icon: faBriefcase, color: "#0284c7" },
  sukien: { name: "Agent Sự kiện", icon: faCalendarAlt, color: "#f59e0b" },
  tuyendung: { name: "Agent Tuyển dụng", icon: faUsers, color: "#10b981" },
  course: { name: "Agent Tư vấn Khóa học", icon: faBookOpen, color: "#3b82f6" },
  chatbot: { name: "Agent Hỏi đáp Chung", icon: faRobot, color: "#64748b" },
  router: { name: "Agent Điều phối (Router)", icon: faRobot, color: "#94a3b8" },
};

function getAgentMeta(agentCode: string) {
  const key = Object.keys(AGENT_ICON_MAP).find(k =>
    agentCode.toLowerCase().includes(k)
  );
  return key ? AGENT_ICON_MAP[key] : { name: agentCode, icon: faRobot, color: "#64748b" };
}

// ── Mini bar chart ────────────────────────────────────────────────────────────
const MiniBarChart: React.FC<{ data: number[]; color: string }> = ({ data, color }) => {
  const max = Math.max(...data, 1);
  return (
    <div className="flex items-end gap-1 h-12">
      {data.map((v, i) => (
        <div
          key={i}
          className="flex-1 rounded-sm transition-all"
          style={{
            height: `${(v / max) * 100}%`,
            background: color,
            opacity: 0.4 + (i / data.length) * 0.6,
          }}
        />
      ))}
    </div>
  );
};

// ── Skeleton loader ────────────────────────────────────────────────────────────
const Skeleton: React.FC<{ className?: string; style?: React.CSSProperties }> = ({ className = "", style }) => (
  <div
    className={`animate-pulse rounded ${className}`}
    style={{ background: "#e2e8f0", ...style }}
  />
);

// ── KPI Card ──────────────────────────────────────────────────────────────────
interface KpiProps {
  icon: any; label: string; value: string;
  chartData: number[]; chartColor: string;
  iconBg: string; iconColor: string;
}
const KpiCard: React.FC<KpiProps> = ({
  icon, label, value, chartData, chartColor, iconBg, iconColor,
}) => (
  <div className="bg-white rounded-2xl p-5" style={{ border: "1px solid #e2e8f0", boxShadow: "0 1px 4px rgba(0,0,0,0.06)" }}>
    <div className="flex items-start justify-between mb-3">
      <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: iconBg }}>
        <FontAwesomeIcon icon={icon} style={{ color: iconColor, fontSize: "1rem" }} />
      </div>
    </div>
    <div className="text-2xl font-bold text-slate-800 mb-0.5">{value}</div>
    <div className="text-xs text-slate-500 mb-3">{label}</div>
    <MiniBarChart data={chartData} color={chartColor} />
  </div>
);

// ── Main ──────────────────────────────────────────────────────────────────────
const Overview: React.FC = () => {
  const [stats, setStats] = useState<OverviewStats | null>(null);
  const [health, setHealth] = useState<ServiceHealth | null>(null);
  const [pipeline, setPipeline] = useState<PipelineHealth | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date>(new Date());

  const fetchData = useCallback(async () => {
    try {
      setError(null);
      const [overviewData, healthData, pipelineData] = await Promise.all([
        adminApi.getOverview(),
        adminApi.getServiceHealth(),
        adminApi.getPipelineHealth(),
      ]);
      setStats(overviewData);
      setHealth(healthData);
      setPipeline(pipelineData);
      setLastUpdated(new Date());
    } catch (err: any) {
      setError(err.message || "Không thể tải dữ liệu");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 60_000); // refresh every 60s
    return () => clearInterval(interval);
  }, [fetchData]);

  const weeklyData = stats?.weekly_trend.map(d => d.messages) || [0];

  // All-green indicator only if all services online
  const allOnline = health?.services.every(s => s.status === "online") ?? false;

  return (
    <div className="p-6 min-h-screen" style={{ background: "#f0f2f5" }}>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl font-bold text-slate-800">Trang tổng quan</h1>
          <p className="text-xs text-slate-500 mt-0.5">
            Cập nhật lần cuối: {lastUpdated.toLocaleString("vi-VN")}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div
            className="flex items-center gap-2 px-3 py-1.5 rounded-xl"
            style={{
              background: allOnline ? "#dcfce7" : "#fef9c3",
              border: `1px solid ${allOnline ? "#86efac" : "#fde68a"}`,
            }}
          >
            <FontAwesomeIcon
              icon={faCircle}
              style={{ color: allOnline ? "#16a34a" : "#d97706", fontSize: "0.5rem" }}
            />
            <span
              className="text-xs font-semibold"
              style={{ color: allOnline ? "#166534" : "#92400e" }}
            >
              {allOnline ? "Hệ thống hoạt động bình thường" : "Một số dịch vụ cần kiểm tra"}
            </span>
          </div>
          <button
            onClick={fetchData}
            disabled={loading}
            className="flex items-center gap-2 px-3 py-1.5 rounded-xl text-sm font-semibold transition-all hover:bg-white"
            style={{ background: "#fff", border: "1px solid #e2e8f0", color: "#64748b" }}
          >
            <FontAwesomeIcon icon={faRotateRight} className={loading ? "animate-spin" : ""} style={{ fontSize: "0.75rem" }} />
            Làm mới
          </button>
        </div>
      </div>

      {/* Error Banner */}
      {error && (
        <div
          className="flex items-center gap-3 p-4 rounded-xl mb-5"
          style={{ background: "#fef2f2", border: "1px solid #fecaca" }}
        >
          <FontAwesomeIcon icon={faTriangleExclamation} style={{ color: "#dc2626" }} />
          <span className="text-sm text-red-700">{error}</span>
          <button onClick={fetchData} className="ml-auto text-xs text-red-600 underline">Thử lại</button>
        </div>
      )}

      {/* ── KPI Row ── */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {loading ? (
          Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="bg-white rounded-2xl p-5" style={{ border: "1px solid #e2e8f0" }}>
              <Skeleton className="w-10 h-10 rounded-xl mb-3" />
              <Skeleton className="h-7 w-20 mb-1 rounded" />
              <Skeleton className="h-3 w-32 mb-3 rounded" />
              <Skeleton className="h-12 w-full rounded" />
            </div>
          ))
        ) : stats ? (
          <>
            <KpiCard
              icon={faComments}
              label="Tin nhắn hôm nay"
              value={stats.conversations.messages_today.toLocaleString("vi-VN")}
              chartData={weeklyData}
              chartColor="#0891b2"
              iconBg="#eff6ff"
              iconColor="#3b82f6"
            />
            <KpiCard
              icon={faUsers}
              label="Tổng người dùng"
              value={stats.users.total.toLocaleString("vi-VN")}
              chartData={weeklyData.map((_, i) => stats.users.active - i * 2)}
              chartColor="#16a34a"
              iconBg="#f0fdf4"
              iconColor="#16a34a"
            />
            <KpiCard
              icon={faComments}
              label="Tổng cuộc trò chuyện"
              value={stats.conversations.total.toLocaleString("vi-VN")}
              chartData={weeklyData}
              chartColor="#7c3aed"
              iconBg="#faf5ff"
              iconColor="#7c3aed"
            />
            <KpiCard
              icon={faChartLine}
              label="Tổng tin nhắn"
              value={stats.conversations.messages_total.toLocaleString("vi-VN")}
              chartData={weeklyData}
              chartColor="#0891b2"
              iconBg="#f0f9ff"
              iconColor="#0891b2"
            />
          </>
        ) : null}
      </div>

      {/* ── Mid row ── */}
      <div className="grid grid-cols-3 gap-4 mb-4">
        {/* Agent Distribution */}
        <div
          className="col-span-1 bg-white rounded-2xl p-5"
          style={{ border: "1px solid #e2e8f0", boxShadow: "0 1px 4px rgba(0,0,0,0.06)" }}
        >
          <div className="font-bold text-slate-700 text-sm mb-4">🤖 Phân bổ Agent</div>
          {loading ? (
            <div className="space-y-3">
              {Array.from({ length: 5 }).map((_, i) => (
                <div key={i}>
                  <Skeleton className="h-3 w-full mb-1 rounded" />
                  <Skeleton className="h-1.5 w-full rounded-full" />
                </div>
              ))}
            </div>
          ) : stats?.agent_distribution.length ? (
            <div className="h-[220px] flex items-center justify-center relative">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={stats.agent_distribution.map(ag => ({ ...ag, displayName: getAgentMeta(ag.agent_code).name || ag.name }))}
                    dataKey="conversations"
                    nameKey="displayName"
                    cx="50%"
                    cy="50%"
                    innerRadius={55}
                    outerRadius={80}
                    paddingAngle={2}
                  >
                    {stats.agent_distribution.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={getAgentMeta(entry.agent_code).color} />
                    ))}
                  </Pie>
                  <RechartsTooltip
                    contentStyle={{ borderRadius: "8px", border: "none", boxShadow: "0 4px 6px -1px rgba(0, 0, 0, 0.1)", fontSize: "12px" }}
                  />
                </PieChart>
              </ResponsiveContainer>
              {/* Overlay center info */}
              <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                <span className="text-[10px] text-slate-400">Hội thoại</span>
                <span className="text-xl font-bold text-slate-700">{stats.conversations.total}</span>
              </div>
            </div>
          ) : (
            <div className="text-xs text-slate-400 text-center py-8">Chưa có dữ liệu</div>
          )}
        </div>

        {/* Weekly Trend */}
        <div
          className="col-span-2 bg-white rounded-2xl p-5 flex flex-col"
          style={{ border: "1px solid #e2e8f0", boxShadow: "0 1px 4px rgba(0,0,0,0.06)" }}
        >
          <div className="font-bold text-slate-700 text-sm mb-4">📈 Xu hướng 7 ngày qua</div>
          {loading ? (
            <div className="space-y-3">
              {Array.from({ length: 7 }).map((_, i) => (
                <div key={i} className="flex items-center gap-3">
                  <Skeleton className="h-3 w-20 rounded" />
                  <Skeleton className="h-5 flex-1 rounded" />
                  <Skeleton className="h-3 w-8 rounded" />
                </div>
              ))}
            </div>
          ) : stats?.weekly_trend.length ? (
            <div className="flex-1 min-h-[200px]">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={stats.weekly_trend.map(d => ({
                  ...d,
                  dateLabel: new Date(d.date).toLocaleDateString("vi-VN", { day: "2-digit", month: "2-digit" })
                }))} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <defs>
                    <linearGradient id="colorMessages" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#0891b2" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#0891b2" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="dateLabel" axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: "#64748b" }} dy={10} />
                  <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: "#64748b" }} />
                  <RechartsTooltip
                    contentStyle={{ borderRadius: "8px", border: "none", boxShadow: "0 4px 6px -1px rgba(0, 0, 0, 0.1)" }}
                    labelStyle={{ color: "#64748b", fontWeight: "bold", marginBottom: "4px" }}
                    itemStyle={{ color: "#0891b2", fontWeight: "bold" }}
                  />
                  <Area type="monotone" dataKey="messages" name="Tin nhắn" stroke="#0891b2" strokeWidth={3} fillOpacity={1} fill="url(#colorMessages)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="text-xs text-slate-400 text-center py-8">Chưa có dữ liệu</div>
          )}
        </div>
      </div>

      {/* ── User Stats Row ── */}
      {stats && !loading && (
        <div className="grid grid-cols-4 gap-4 mb-4">
          {[
            { label: "Tổng người dùng", value: stats.users.total, color: "#0891b2", bg: "#eff6ff" },
            { label: "Đang hoạt động", value: stats.users.active, color: "#16a34a", bg: "#f0fdf4" },
            { label: "Sinh viên", value: stats.users.students, color: "#7c3aed", bg: "#faf5ff" },
            { label: "Quản trị viên", value: stats.users.admins, color: "#ea580c", bg: "#fff7ed" },
          ].map((item) => (
            <div
              key={item.label}
              className="bg-white rounded-2xl px-5 py-4 flex items-center gap-4"
              style={{ border: "1px solid #e2e8f0", boxShadow: "0 1px 4px rgba(0,0,0,0.06)" }}
            >
              <div className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0" style={{ background: item.bg }}>
                <FontAwesomeIcon icon={faUsers} style={{ color: item.color, fontSize: "0.9rem" }} />
              </div>
              <div>
                <div className="text-xl font-bold" style={{ color: item.color }}>
                  {item.value.toLocaleString("vi-VN")}
                </div>
                <div className="text-xs text-slate-500">{item.label}</div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* ── Service Health ── */}
      <div
        className="bg-white rounded-2xl p-5"
        style={{ border: "1px solid #e2e8f0", boxShadow: "0 1px 4px rgba(0,0,0,0.06)" }}
      >
        <div className="font-bold text-slate-700 text-sm mb-4">💓 Trạng thái dịch vụ</div>
        {loading ? (
          <div className="grid grid-cols-3 lg:grid-cols-6 gap-3">
            {Array.from({ length: 3 }).map((_, i) => (
              <Skeleton key={i} className="h-20 rounded-xl" />
            ))}
          </div>
        ) : health?.services.length ? (
          <div className="grid grid-cols-3 lg:grid-cols-6 gap-3">
            {health.services.map((svc) => (
              <div
                key={svc.name}
                className="rounded-xl p-3 text-center"
                style={{
                  background: svc.status === "online" ? "#f0fdf4" : svc.status === "down" ? "#fef2f2" : "#fefce8",
                  border: `1px solid ${svc.status === "online" ? "#bbf7d0" : svc.status === "down" ? "#fecaca" : "#fde68a"}`,
                }}
              >
                <div
                  className="w-2 h-2 rounded-full mx-auto mb-2"
                  style={{
                    background: svc.status === "online" ? "#16a34a" : svc.status === "down" ? "#dc2626" : "#d97706",
                  }}
                />
                <div className="text-xs font-semibold text-slate-700 leading-tight">{svc.name}</div>
                <div
                  className="text-xs mt-1"
                  style={{
                    color: svc.status === "online" ? "#16a34a" : svc.status === "down" ? "#dc2626" : "#d97706",
                  }}
                >
                  {svc.latency_ms != null ? `${svc.latency_ms}ms` : svc.status}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-xs text-slate-400 text-center py-4">
            Không thể kiểm tra dịch vụ
          </div>
        )}
      </div>

      {/* ── Data Pipeline (ChromaDB) ── */}
      <div
        className="bg-white rounded-2xl p-5 mt-4"
        style={{ border: "1px solid #e2e8f0", boxShadow: "0 1px 4px rgba(0,0,0,0.06)" }}
      >
        <div className="font-bold text-slate-700 text-sm mb-4">📚 Data Pipeline (ChromaDB)</div>
        {loading ? (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-16 rounded-xl" />
            ))}
          </div>
        ) : pipeline?.chromadb ? (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            {Object.entries(pipeline.chromadb)
              .sort(([, a], [, b]) => b - a)
              .map(([col, count]) => (
                <div key={col} className="rounded-xl p-3 bg-slate-50 border border-slate-100 flex items-center justify-between">
                  <div className="text-xs font-medium text-slate-600 truncate mr-2" title={col}>{col}</div>
                  <div className="text-sm font-bold text-indigo-600 bg-indigo-50 px-2 py-1 rounded-lg">
                    {count.toLocaleString("vi-VN")}
                  </div>
                </div>
              ))}
          </div>
        ) : (
          <div className="text-xs text-slate-400 text-center py-4">
            Không thể tải dữ liệu Data Pipeline
          </div>
        )}
      </div>
    </div>
  );
};

export default Overview;