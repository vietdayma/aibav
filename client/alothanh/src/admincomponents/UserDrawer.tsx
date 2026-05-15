import React, { useState, useEffect } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faXmark, faPencil, faUser,
  faEnvelope, faPhone, faIdBadge,
  faGraduationCap, faShieldHalved, faToggleOn, faToggleOff,
  faClock,
} from "@fortawesome/free-solid-svg-icons";
import { User, UpdateUserPayload, UserRole } from "../types/user";

interface Props {
  user: User;
  mode: "view" | "edit";
  onClose: () => void;
  onSave: (id: string, data: UpdateUserPayload) => void;
  onSwitchEdit: () => void;
}

const ROLE_OPTIONS: { value: UserRole; label: string }[] = [
  { value: "student", label: "Sinh viên" },
  { value: "admin",   label: "Admin" },
  { value: "staff",   label: "Nhân viên" },
];

const MAJOR_OPTIONS = [
  "TCNH","KTPM","KTQT","KTTM","TCCK","QTKD","KHDT","NGKT","LUATKT",
  "HTTTQL","ANTT","MHDL","KTOANTHD","KTDT","TTTC","QLTC","ECOM",
];

const getInitials = (name: string) =>
  name.split(" ").map((w) => w[0]).slice(-2).join("").toUpperCase();

const AVATAR_COLORS = ["#0891b2","#7c3aed","#16a34a","#ea580c","#db2777"];
const getAvatarColor = (name: string) => AVATAR_COLORS[name.charCodeAt(0) % AVATAR_COLORS.length];

const formatDate = (iso: string | null) => {
  if (!iso) return "Chưa đăng nhập";
  return new Date(iso).toLocaleString("vi-VN");
};

// ── Field row ─────────────────────────────────────────────────────────────────
const InfoRow: React.FC<{ icon: any; label: string; value: string }> = ({ icon, label, value }) => (
  <div className="flex items-start gap-3 py-2.5 border-b" style={{ borderColor: "#f1f5f9" }}>
    <div className="w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 mt-0.5" style={{ background: "#f1f5f9" }}>
      <FontAwesomeIcon icon={icon} className="text-xs" style={{ color: "#64748b" }} />
    </div>
    <div className="min-w-0 flex-1">
      <div className="text-xs text-slate-400 mb-0.5">{label}</div>
      <div className="text-sm font-medium text-slate-700 truncate">{value || "—"}</div>
    </div>
  </div>
);

const UserDrawer: React.FC<Props> = ({ user, mode, onClose, onSave, onSwitchEdit }) => {
  const [form, setForm] = useState<UpdateUserPayload>({
    full_name: user.full_name,
    email: user.email,
    phone: user.phone || "",
    student_id: user.student_id || "",
    role: user.role,
    major_code: user.major_code || "",
    year: user.year || undefined,
    faculty: user.faculty || "",
    is_active: user.is_active,
  });

  useEffect(() => {
    setForm({
      full_name: user.full_name,
      email: user.email,
      phone: user.phone || "",
      student_id: user.student_id || "",
      role: user.role,
      major_code: user.major_code || "",
      year: user.year || undefined,
      faculty: user.faculty || "",
      is_active: user.is_active,
    });
  }, [user]);

  const handleSave = () => onSave(user.id, form);

  const isEdit = mode === "edit";
  const avatarBg = getAvatarColor(user.full_name);

  return (
    <>
      {/* Overlay */}
      <div
        className="fixed inset-0 z-40 transition-opacity"
        style={{ background: "rgba(15,23,42,0.45)", backdropFilter: "blur(2px)" }}
        onClick={onClose}
      />

      {/* Drawer */}
      <div
        className="fixed right-0 top-0 bottom-0 z-50 flex flex-col"
        style={{
          width: 420,
          background: "#fff",
          boxShadow: "-8px 0 32px rgba(0,0,0,0.12)",
          animation: "slideInRight 0.25s ease-out",
        }}
      >
        {/* ── Header ── */}
        <div
          className="flex items-center justify-between px-6 py-4 border-b flex-shrink-0"
          style={{ borderColor: "#e2e8f0" }}
        >
          <div>
            <h2 className="font-bold text-slate-800 text-base">
              {isEdit ? "Chỉnh sửa người dùng" : "Thông tin người dùng"}
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              {isEdit ? "Cập nhật thông tin tài khoản" : "Chi tiết tài khoản"}
            </p>
          </div>
          <button
            onClick={onClose}
            className="w-8 h-8 rounded-lg flex items-center justify-center text-slate-400 hover:bg-slate-100 hover:text-slate-600 transition-all"
          >
            <FontAwesomeIcon icon={faXmark} />
          </button>
        </div>

        {/* ── Scrollable Body ── */}
        <div className="flex-1 overflow-y-auto px-6 py-5">
          {/* Avatar section */}
          <div className="flex flex-col items-center mb-6">
            {user.avatar_url ? (
              <img
                src={user.avatar_url}
                alt={user.full_name}
                className="w-20 h-20 rounded-full object-cover border-4 border-white shadow-lg"
              />
            ) : (
              <div
                className="w-20 h-20 rounded-full flex items-center justify-center text-white font-bold text-2xl shadow-lg"
                style={{ background: `linear-gradient(135deg, ${avatarBg}, ${avatarBg}aa)` }}
              >
                {getInitials(user.full_name)}
              </div>
            )}
            <div className="mt-3 text-center">
              <div className="font-bold text-slate-800 text-base">{user.full_name}</div>
              <div className="text-xs text-slate-400 mt-0.5">
                {user.role === "admin" ? "Admin hệ thống" : user.role === "staff" ? "Nhân viên" : "Sinh viên"}
              </div>
            </div>
          </div>

          {isEdit ? (
            /* ── Edit Form ── */
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                {/* Full name */}
                <div className="col-span-2">
                  <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Họ và tên</label>
                  <input
                    type="text" value={form.full_name || ""}
                    onChange={(e) => setForm((f) => ({ ...f, full_name: e.target.value }))}
                    className="w-full px-3 py-2.5 text-sm rounded-xl outline-none transition-all"
                    style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
                    onFocus={(e) => (e.target.style.borderColor = "#0891b2")}
                    onBlur={(e) => (e.target.style.borderColor = "#e2e8f0")}
                  />
                </div>

                {/* Student ID */}
                <div>
                  <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Mã SV / Nhân viên</label>
                  <input
                    type="text" value={form.student_id || ""}
                    onChange={(e) => setForm((f) => ({ ...f, student_id: e.target.value }))}
                    className="w-full px-3 py-2.5 text-sm rounded-xl outline-none"
                    style={{ border: "1.5px solid #e2e8f0", color: "#334155", fontFamily: "monospace" }}
                    onFocus={(e) => (e.target.style.borderColor = "#0891b2")}
                    onBlur={(e) => (e.target.style.borderColor = "#e2e8f0")}
                  />
                </div>

                {/* Year */}
                <div>
                  <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Năm học</label>
                  <input
                    type="number" min={1} max={5} value={form.year || ""}
                    onChange={(e) => setForm((f) => ({ ...f, year: Number(e.target.value) || undefined }))}
                    className="w-full px-3 py-2.5 text-sm rounded-xl outline-none"
                    style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
                    onFocus={(e) => (e.target.style.borderColor = "#0891b2")}
                    onBlur={(e) => (e.target.style.borderColor = "#e2e8f0")}
                  />
                </div>

                {/* Email */}
                <div className="col-span-2">
                  <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Email</label>
                  <input
                    type="email" value={form.email || ""}
                    onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))}
                    className="w-full px-3 py-2.5 text-sm rounded-xl outline-none"
                    style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
                    onFocus={(e) => (e.target.style.borderColor = "#0891b2")}
                    onBlur={(e) => (e.target.style.borderColor = "#e2e8f0")}
                  />
                </div>

                {/* Phone */}
                <div className="col-span-2">
                  <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Số điện thoại</label>
                  <input
                    type="tel" value={form.phone || ""}
                    onChange={(e) => setForm((f) => ({ ...f, phone: e.target.value }))}
                    className="w-full px-3 py-2.5 text-sm rounded-xl outline-none"
                    style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
                    onFocus={(e) => (e.target.style.borderColor = "#0891b2")}
                    onBlur={(e) => (e.target.style.borderColor = "#e2e8f0")}
                  />
                </div>

                {/* Major */}
                <div>
                  <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Ngành học</label>
                  <select
                    value={form.major_code || ""}
                    onChange={(e) => setForm((f) => ({ ...f, major_code: e.target.value }))}
                    className="w-full px-3 py-2.5 text-sm rounded-xl outline-none"
                    style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
                  >
                    <option value="">-- Chọn ngành --</option>
                    {MAJOR_OPTIONS.map((m) => <option key={m} value={m}>{m}</option>)}
                  </select>
                </div>

                {/* Faculty */}
                <div>
                  <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Phòng ban</label>
                  <input
                    type="text" value={form.faculty || ""}
                    onChange={(e) => setForm((f) => ({ ...f, faculty: e.target.value }))}
                    className="w-full px-3 py-2.5 text-sm rounded-xl outline-none"
                    style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
                    onFocus={(e) => (e.target.style.borderColor = "#0891b2")}
                    onBlur={(e) => (e.target.style.borderColor = "#e2e8f0")}
                    placeholder="VD: Phòng Đào tạo"
                  />
                </div>

                {/* Role */}
                <div>
                  <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Vai trò</label>
                  <select
                    value={form.role || "student"}
                    onChange={(e) => setForm((f) => ({ ...f, role: e.target.value as UserRole }))}
                    className="w-full px-3 py-2.5 text-sm rounded-xl outline-none"
                    style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
                  >
                    {ROLE_OPTIONS.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
                  </select>
                </div>

                {/* Status toggle */}
                <div>
                  <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Trạng thái</label>
                  <button
                    onClick={() => setForm((f) => ({ ...f, is_active: !f.is_active }))}
                    className="w-full px-3 py-2.5 text-sm rounded-xl flex items-center justify-between font-medium transition-all"
                    style={{
                      border: "1.5px solid",
                      borderColor: form.is_active ? "#86efac" : "#fca5a5",
                      background: form.is_active ? "#f0fdf4" : "#fff1f2",
                      color: form.is_active ? "#166534" : "#991b1b",
                    }}
                  >
                    <span>{form.is_active ? "Hoạt động" : "Bị khóa"}</span>
                    <FontAwesomeIcon icon={form.is_active ? faToggleOn : faToggleOff} className="text-lg" />
                  </button>
                </div>
              </div>
            </div>
          ) : (
            /* ── View mode ── */
            <div>
              <InfoRow icon={faUser}         label="Họ và tên"    value={user.full_name} />
              <InfoRow icon={faIdBadge}      label="Mã SV / NV"   value={user.student_id || "—"} />
              <InfoRow icon={faEnvelope}     label="Email"         value={user.email} />
              <InfoRow icon={faPhone}        label="Điện thoại"    value={user.phone || "—"} />
              <InfoRow icon={faGraduationCap} label="Ngành"        value={`${user.major_code || "—"}${user.year ? ` · Năm ${user.year}` : ""}`} />
              <InfoRow icon={faShieldHalved} label="Vai trò"       value={ROLE_OPTIONS.find(r => r.value === user.role)?.label || user.role} />
              <InfoRow icon={faClock}        label="Đăng nhập cuối" value={formatDate(user.last_login_at)} />
            </div>
          )}
        </div>

        {/* ── Footer ── */}
        <div
          className="px-6 py-4 border-t flex gap-3 flex-shrink-0"
          style={{ borderColor: "#e2e8f0" }}
        >
          {isEdit ? (
            <>
              <button
                onClick={handleSave}
                className="flex-1 py-2.5 rounded-xl text-white text-sm font-bold transition-all hover:opacity-90 active:scale-95"
                style={{ background: "linear-gradient(135deg,#0891b2,#0284c7)" }}
              >
                Lưu thay đổi
              </button>
              <button
                onClick={onClose}
                className="px-5 py-2.5 rounded-xl text-sm font-semibold transition-all hover:bg-slate-100"
                style={{ color: "#64748b", border: "1.5px solid #e2e8f0" }}
              >
                Hủy
              </button>
            </>
          ) : (
            <>
              <button
                onClick={onSwitchEdit}
                className="flex-1 py-2.5 rounded-xl text-white text-sm font-bold transition-all hover:opacity-90"
                style={{ background: "linear-gradient(135deg,#0891b2,#0284c7)" }}
              >
                <FontAwesomeIcon icon={faPencil} className="mr-2" />
                Chỉnh sửa
              </button>
              <button
                onClick={onClose}
                className="px-5 py-2.5 rounded-xl text-sm font-semibold transition-all hover:bg-slate-100"
                style={{ color: "#64748b", border: "1.5px solid #e2e8f0" }}
              >
                Đóng
              </button>
            </>
          )}
        </div>
      </div>

      <style>{`
        @keyframes slideInRight {
          from { transform: translateX(100%); opacity: 0; }
          to   { transform: translateX(0);    opacity: 1; }
        }
      `}</style>
    </>
  );
};

export default UserDrawer;
