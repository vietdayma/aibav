import React from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faEye, faPencil, faTrash,
  faChevronLeft, faChevronRight,
  faSort, faSortUp, faSortDown,
} from "@fortawesome/free-solid-svg-icons";
import { User } from "../types/user";

interface Props {
  users: User[];
  loading: boolean;
  onView: (u: User) => void;
  onEdit: (u: User) => void;
  onDelete: (u: User) => void;
  currentPage: number;
  totalPages: number;
  onPageChange: (p: number) => void;
  total: number;
  pageSize: number;
}

// ── Helpers ───────────────────────────────────────────────────────────────────
const ROLE_MAP: Record<string, { label: string; bg: string; color: string }> = {
  student: { label: "Sinh viên", bg: "#dbeafe", color: "#1d4ed8" },
  admin:   { label: "Admin",     bg: "#ede9fe", color: "#6d28d9" },
  staff:   { label: "Nhân viên", bg: "#fef9c3", color: "#92400e" },
};

const AVATAR_COLORS = ["#0891b2","#7c3aed","#16a34a","#ea580c","#db2777","#0284c7"];

const getInitials = (name: string) =>
  name.split(" ").map((w) => w[0]).slice(-2).join("").toUpperCase();

const getAvatarColor = (name: string) =>
  AVATAR_COLORS[name.charCodeAt(0) % AVATAR_COLORS.length];

const formatDate = (iso: string | null) => {
  if (!iso) return "—";
  const d = new Date(iso);
  const diff = Date.now() - d.getTime();
  const h = Math.floor(diff / 3600000);
  if (h < 1) return "Vừa xong";
  if (h < 24) return `${h}h trước`;
  if (h < 48) return "Hôm qua";
  return d.toLocaleDateString("vi-VN");
};

// ── Skeleton row ─────────────────────────────────────────────────────────────
const SkeletonRow = () => (
  <tr>
    {[...Array(7)].map((_, i) => (
      <td key={i} className="px-4 py-3">
        <div
          className="h-4 rounded animate-pulse"
          style={{ background: "#e2e8f0", width: i === 0 ? "80%" : i === 1 ? "60%" : "70%" }}
        />
      </td>
    ))}
  </tr>
);

// ── Pagination ────────────────────────────────────────────────────────────────
const Pagination: React.FC<{ current: number; total: number; pageSize: number; totalPages: number; onChange: (p: number) => void }> = ({
  current, total, pageSize, totalPages, onChange,
}) => {
  const from = (current - 1) * pageSize + 1;
  const to = Math.min(current * pageSize, total);

  const pages: (number | "...")[] = [];
  if (totalPages <= 7) {
    for (let i = 1; i <= totalPages; i++) pages.push(i);
  } else {
    pages.push(1);
    if (current > 3) pages.push("...");
    for (let i = Math.max(2, current - 1); i <= Math.min(totalPages - 1, current + 1); i++) pages.push(i);
    if (current < totalPages - 2) pages.push("...");
    pages.push(totalPages);
  }

  return (
    <div className="flex items-center justify-between px-5 py-3 border-t" style={{ borderColor: "#f1f5f9" }}>
      <span className="text-xs text-slate-500">
        Hiển thị {from}–{to} trong tổng số <strong>{total.toLocaleString("vi-VN")}</strong> bản ghi
      </span>
      <div className="flex items-center gap-1">
        <button
          onClick={() => onChange(current - 1)}
          disabled={current === 1}
          className="w-8 h-8 rounded-lg flex items-center justify-center text-sm transition-all disabled:opacity-30"
          style={{ color: "#64748b" }}
        >
          <FontAwesomeIcon icon={faChevronLeft} className="text-xs" />
        </button>
        {pages.map((p, i) =>
          p === "..." ? (
            <span key={`dots-${i}`} className="w-8 h-8 flex items-center justify-center text-slate-400 text-xs">…</span>
          ) : (
            <button
              key={p}
              onClick={() => onChange(p as number)}
              className="w-8 h-8 rounded-lg flex items-center justify-center text-xs font-semibold transition-all"
              style={{
                background: current === p ? "#0891b2" : "transparent",
                color: current === p ? "#fff" : "#64748b",
              }}
            >
              {p}
            </button>
          )
        )}
        <button
          onClick={() => onChange(current + 1)}
          disabled={current === totalPages}
          className="w-8 h-8 rounded-lg flex items-center justify-center text-sm transition-all disabled:opacity-30"
          style={{ color: "#64748b" }}
        >
          <FontAwesomeIcon icon={faChevronRight} className="text-xs" />
        </button>
      </div>
    </div>
  );
};

// ── Main Component ────────────────────────────────────────────────────────────
const UserTable: React.FC<Props> = ({
  users, loading, onView, onEdit, onDelete,
  currentPage, totalPages, onPageChange, total, pageSize,
}) => {
  const THEAD = [
    { label: "Họ và tên" },
    { label: "Mã SV" },
    { label: "Email" },
    { label: "Ngành" },
    { label: "Vai trò" },
    { label: "Trạng thái" },
    { label: "Hành động" },
  ];

  return (
    <div
      className="bg-white rounded-2xl overflow-hidden"
      style={{ border: "1px solid #e2e8f0", boxShadow: "0 1px 4px rgba(0,0,0,0.06)" }}
    >
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr style={{ background: "#f8fafc", borderBottom: "1px solid #e2e8f0" }}>
              <th className="w-10 px-4 py-3">
                <input type="checkbox" className="rounded" />
              </th>
              {THEAD.map((h) => (
                <th
                  key={h.label}
                  className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider"
                  style={{ color: "#64748b", whiteSpace: "nowrap" }}
                >
                  {h.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading ? (
              [...Array(8)].map((_, i) => <SkeletonRow key={i} />)
            ) : users.length === 0 ? (
              <tr>
                <td colSpan={8} className="py-16 text-center text-slate-400 text-sm">
                  <div className="text-4xl mb-3">👥</div>
                  <div>Không tìm thấy người dùng nào</div>
                </td>
              </tr>
            ) : (
              users.map((user, idx) => {
                const role = ROLE_MAP[user.role] || ROLE_MAP.student;
                return (
                  <tr
                    key={user.id}
                    className="transition-colors hover:bg-slate-50 border-b"
                    style={{ borderColor: "#f1f5f9" }}
                  >
                    <td className="px-4 py-3">
                      <input type="checkbox" className="rounded" />
                    </td>

                    {/* ── Name + Avatar ── */}
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-3">
                        {user.avatar_url ? (
                          <img src={user.avatar_url} alt={user.full_name}
                            className="w-9 h-9 rounded-full object-cover flex-shrink-0" />
                        ) : (
                          <div
                            className="w-9 h-9 rounded-full flex items-center justify-center text-white font-bold text-xs flex-shrink-0"
                            style={{ background: getAvatarColor(user.full_name) }}
                          >
                            {getInitials(user.full_name)}
                          </div>
                        )}
                        <div className="min-w-0">
                          <div className="font-semibold text-sm text-slate-800 truncate">{user.full_name}</div>
                          <div className="text-xs text-slate-400 truncate">{user.faculty || "—"}</div>
                        </div>
                      </div>
                    </td>

                    <td className="px-4 py-3 text-sm text-slate-600 font-mono">
                      {user.student_id || "—"}
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-600 truncate max-w-[180px]">
                      {user.email}
                    </td>
                    <td className="px-4 py-3 text-sm text-slate-600">
                      {user.major_code || "—"}
                      {user.year ? <span className="text-slate-400 ml-1">· K{user.year + 18}</span> : null}
                    </td>

                    {/* ── Role badge ── */}
                    <td className="px-4 py-3">
                      <span
                        className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold"
                        style={{ background: role.bg, color: role.color }}
                      >
                        {role.label}
                      </span>
                    </td>

                    {/* ── Status badge ── */}
                    <td className="px-4 py-3">
                      <span
                        className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold"
                        style={{
                          background: user.is_active ? "#dcfce7" : "#fee2e2",
                          color: user.is_active ? "#166534" : "#991b1b",
                        }}
                      >
                        <span
                          className="w-1.5 h-1.5 rounded-full"
                          style={{ background: user.is_active ? "#16a34a" : "#dc2626" }}
                        />
                        {user.is_active ? "Hoạt động" : "Bị khóa"}
                      </span>
                    </td>

                    {/* ── Actions ── */}
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-1">
                        <button
                          onClick={() => onView(user)}
                          className="w-8 h-8 rounded-lg flex items-center justify-center transition-all hover:bg-blue-50"
                          style={{ color: "#3b82f6" }} title="Xem"
                        >
                          <FontAwesomeIcon icon={faEye} className="text-xs" />
                        </button>
                        <button
                          onClick={() => onEdit(user)}
                          className="w-8 h-8 rounded-lg flex items-center justify-center transition-all hover:bg-amber-50"
                          style={{ color: "#f59e0b" }} title="Chỉnh sửa"
                        >
                          <FontAwesomeIcon icon={faPencil} className="text-xs" />
                        </button>
                        <button
                          onClick={() => onDelete(user)}
                          className="w-8 h-8 rounded-lg flex items-center justify-center transition-all hover:bg-red-50"
                          style={{ color: "#dc2626" }} title="Xóa"
                        >
                          <FontAwesomeIcon icon={faTrash} className="text-xs" />
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>

      {/* ── Pagination ── */}
      {totalPages > 1 && (
        <Pagination
          current={currentPage}
          total={total}
          pageSize={pageSize}
          totalPages={totalPages}
          onChange={onPageChange}
        />
      )}
    </div>
  );
};

export default UserTable;
