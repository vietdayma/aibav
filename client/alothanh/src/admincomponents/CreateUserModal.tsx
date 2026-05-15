import React, { useState } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faXmark, faUserPlus, faEye, faEyeSlash } from "@fortawesome/free-solid-svg-icons";
import { CreateUserPayload, UserRole } from "../types/user";

interface Props {
  onClose: () => void;
  onSave: (data: CreateUserPayload) => void;
}

const ROLE_OPTIONS: { value: UserRole; label: string }[] = [
  { value: "student", label: "Sinh viên" },
  { value: "admin",   label: "Admin" },
];

const MAJOR_OPTIONS = [
  "TCNH","KTPM","KTQT","KTTM","TCCK","QTKD","KHDT","NGKT","LUATKT",
  "HTTTQL","ANTT","MHDL","KTOANTHD","KTDT","TTTC","QLTC","ECOM",
];

const Field = ({
  label, name, type = "text", placeholder, required = false,
  value, error, onChange, showPassword, onTogglePassword
}: {
  label: string; name: keyof CreateUserPayload; type?: string; placeholder?: string; required?: boolean;
  value: string; error?: string; onChange: (val: string) => void;
  showPassword?: boolean; onTogglePassword?: () => void;
}) => (
  <div>
    <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">
      {label}{required && <span className="text-red-500 ml-1">*</span>}
    </label>
    <div className="relative">
      <input
        type={name === "password" ? (showPassword ? "text" : "password") : type}
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value)}
        className="w-full px-3 py-2.5 text-sm rounded-xl outline-none transition-all"
        style={{
          border: `1.5px solid ${error ? "#fca5a5" : "#e2e8f0"}`,
          color: "#334155",
          background: error ? "#fff1f2" : "#fff",
        }}
        onFocus={(e) => { if (!error) e.target.style.borderColor = "#0891b2"; }}
        onBlur={(e) => { if (!error) e.target.style.borderColor = "#e2e8f0"; }}
      />
      {name === "password" && onTogglePassword && (
        <button
          type="button"
          onClick={onTogglePassword}
          className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
        >
          <FontAwesomeIcon icon={showPassword ? faEyeSlash : faEye} className="text-sm" />
        </button>
      )}
    </div>
    {error && <p className="text-red-500 text-xs mt-1">{error}</p>}
  </div>
);

const CreateUserModal: React.FC<Props> = ({ onClose, onSave }) => {
  const [form, setForm] = useState<CreateUserPayload>({
    email: "",
    full_name: "",
    role: "student",
    password: "",
    student_id: "",
    phone: "",
    major_code: "",
    year: undefined,
    faculty: "",
  });
  const [errors, setErrors] = useState<Partial<Record<keyof CreateUserPayload, string>>>({});
  const [showPassword, setShowPassword] = useState(false);

  const validate = () => {
    const errs: typeof errors = {};
    if (!form.full_name.trim()) errs.full_name = "Bắt buộc";
    if (!form.email.trim()) errs.email = "Bắt buộc";
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) errs.email = "Email không hợp lệ";
    if (!form.password || form.password.length < 8) errs.password = "Tối thiểu 8 ký tự";
    setErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const handleSubmit = () => {
    if (validate()) onSave(form);
  };



  return (
    <>
      <div
        className="fixed inset-0 z-50"
        style={{ background: "rgba(15,23,42,0.55)", backdropFilter: "blur(3px)" }}
        onClick={onClose}
      />

      <div
        className="fixed z-50 bg-white rounded-2xl shadow-2xl overflow-hidden flex flex-col"
        style={{
          top: "50%", left: "50%",
          transform: "translate(-50%,-50%)",
          width: 520,
          maxHeight: "90vh",
          animation: "fadeScaleIn 0.2s ease-out",
        }}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b flex-shrink-0" style={{ borderColor: "#e2e8f0" }}>
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: "linear-gradient(135deg,#0891b2,#7c3aed)" }}>
              <FontAwesomeIcon icon={faUserPlus} className="text-white text-sm" />
            </div>
            <div>
              <h2 className="font-bold text-slate-800">Thêm người dùng mới</h2>
              <p className="text-xs text-slate-400">Tạo tài khoản cho sinh viên hoặc nhân viên</p>
            </div>
          </div>
          <button onClick={onClose} className="w-8 h-8 rounded-lg flex items-center justify-center text-slate-400 hover:bg-slate-100 transition-all">
            <FontAwesomeIcon icon={faXmark} />
          </button>
        </div>

        {/* Body */}
        <div className="overflow-y-auto flex-1 px-6 py-5">
          <div className="grid grid-cols-2 gap-4">
            <div className="col-span-2">
              <Field 
                label="Họ và tên" name="full_name" required placeholder="VD: Nguyễn Văn An" 
                value={form.full_name || ""} error={errors.full_name} 
                onChange={(v) => { setForm(f => ({...f, full_name: v})); if(errors.full_name) setErrors(e => ({...e, full_name: undefined})); }} 
              />
            </div>
            <Field 
              label="Email" name="email" type="email" required placeholder="sv@hvnh.edu.vn" 
              value={form.email || ""} error={errors.email} 
              onChange={(v) => { setForm(f => ({...f, email: v})); if(errors.email) setErrors(e => ({...e, email: undefined})); }} 
            />
            <Field 
              label="Mật khẩu" name="password" required placeholder="Tối thiểu 8 ký tự" 
              value={form.password || ""} error={errors.password} 
              onChange={(v) => { setForm(f => ({...f, password: v})); if(errors.password) setErrors(e => ({...e, password: undefined})); }} 
              showPassword={showPassword} onTogglePassword={() => setShowPassword(v => !v)}
            />
            <Field 
              label="Mã SV / NV" name="student_id" placeholder="VD: 22A4050001" 
              value={form.student_id || ""} error={errors.student_id} 
              onChange={(v) => { setForm(f => ({...f, student_id: v})); if(errors.student_id) setErrors(e => ({...e, student_id: undefined})); }} 
            />
            <Field 
              label="Số điện thoại" name="phone" type="tel" placeholder="0912 xxx xxx" 
              value={form.phone || ""} error={errors.phone} 
              onChange={(v) => { setForm(f => ({...f, phone: v})); if(errors.phone) setErrors(e => ({...e, phone: undefined})); }} 
            />

            {/* Role */}
            <div>
              <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Vai trò <span className="text-red-500">*</span></label>
              <select
                value={form.role}
                onChange={(e) => setForm((f) => ({ ...f, role: e.target.value as UserRole }))}
                className="w-full px-3 py-2.5 text-sm rounded-xl outline-none"
                style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
              >
                {ROLE_OPTIONS.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
              </select>
            </div>

            {/* Year */}
            {form.role !== "admin" && (
              <div>
                <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Năm học</label>
                <input
                  type="number" min={1} max={5} placeholder="1–5"
                  value={form.year || ""}
                  onChange={(e) => setForm((f) => ({ ...f, year: Number(e.target.value) || undefined }))}
                  className="w-full px-3 py-2.5 text-sm rounded-xl outline-none"
                  style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
                  onFocus={(e) => (e.target.style.borderColor = "#0891b2")}
                  onBlur={(e) => (e.target.style.borderColor = "#e2e8f0")}
                />
              </div>
            )}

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
                type="text" placeholder="VD: Phòng Đào tạo"
                value={form.faculty || ""}
                onChange={(e) => setForm((f) => ({ ...f, faculty: e.target.value }))}
                className="w-full px-3 py-2.5 text-sm rounded-xl outline-none"
                style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
                onFocus={(e) => (e.target.style.borderColor = "#0891b2")}
                onBlur={(e) => (e.target.style.borderColor = "#e2e8f0")}
              />
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t flex gap-3 flex-shrink-0" style={{ borderColor: "#e2e8f0" }}>
          <button
            onClick={handleSubmit}
            className="flex-1 py-2.5 rounded-xl text-white text-sm font-bold transition-all hover:opacity-90 active:scale-95"
            style={{ background: "linear-gradient(135deg,#0891b2,#0284c7)" }}
          >
            <FontAwesomeIcon icon={faUserPlus} className="mr-2" />
            Tạo tài khoản
          </button>
          <button
            onClick={onClose}
            className="px-5 py-2.5 rounded-xl text-sm font-semibold hover:bg-slate-100 transition-all"
            style={{ color: "#64748b", border: "1.5px solid #e2e8f0" }}
          >
            Hủy
          </button>
        </div>
      </div>

      <style>{`
        @keyframes fadeScaleIn {
          from { opacity:0; transform:translate(-50%,-50%) scale(0.92); }
          to   { opacity:1; transform:translate(-50%,-50%) scale(1); }
        }
      `}</style>
    </>
  );
};

export default CreateUserModal;
