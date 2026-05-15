import React, { useState, useEffect, useCallback, useRef } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faCalendarAlt, faGraduationCap, faPlus, faPencil, faTrash,
  faMagnifyingGlass, faCalendarCheck, faUsers, faXmark,
  faCheck, faClock, faMapMarkerAlt, faTag, faToggleOn,
  faRotateRight, faTriangleExclamation,
} from "@fortawesome/free-solid-svg-icons";
import adminApi, { EventItem, ScholarshipItem, CreateEventPayload, CreateScholarshipPayload } from "../apis/adminApi";


type SubTab = "events" | "scholarships";

// ── Helpers ───────────────────────────────────────────────────────────────────
const STATUS_EVENT: Record<string, { label: string; bg: string; color: string }> = {
  upcoming: { label: "Sắp diễn ra", bg: "#dbeafe", color: "#1d4ed8" },
  ongoing:  { label: "Đang diễn ra", bg: "#dcfce7", color: "#166534" },
  ended:    { label: "Đã kết thúc",  bg: "#f1f5f9", color: "#64748b" },
};

const STATUS_SCHOLARSHIP: Record<string, { label: string; bg: string; color: string }> = {
  open:   { label: "Đang mở",  bg: "#dcfce7", color: "#166534" },
  closed: { label: "Đã đóng", bg: "#fee2e2", color: "#991b1b" },
  draft:  { label: "Nháp",    bg: "#fef9c3", color: "#854d0e" },
};

const CAT_SCHOLARSHIP: Record<string, { label: string; bg: string; color: string }> = {
  internal: { label: "Nội bộ HVNH", bg: "#ede9fe", color: "#6d28d9" },
  external: { label: "Ngoài trường", bg: "#ffedd5", color: "#c2410c" },
};

const ProgressBar: React.FC<{ value: number; max: number; color: string }> = ({ value, max, color }) => (
  <div className="mt-1 h-1.5 rounded-full" style={{ background: "#f1f5f9" }}>
    <div
      className="h-1.5 rounded-full transition-all"
      style={{ width: `${Math.min((value / Math.max(max, 1)) * 100, 100)}%`, background: color }}
    />
  </div>
);

const Skeleton: React.FC<{ className?: string }> = ({ className = "" }) => (
  <div className={`animate-pulse rounded bg-slate-200 ${className}`} />
);

// ── Toast ─────────────────────────────────────────────────────────────────────
interface ToastMsg { id: number; type: "success" | "error"; text: string }
const Toast: React.FC<{ toasts: ToastMsg[]; onDismiss: (id: number) => void }> = ({ toasts, onDismiss }) => (
  <div className="fixed bottom-6 right-6 z-50 flex flex-col gap-2">
    {toasts.map((t) => (
      <div
        key={t.id}
        className="flex items-center gap-3 px-4 py-3 rounded-xl shadow-lg text-white text-sm font-medium cursor-pointer"
        style={{ background: t.type === "success" ? "#16a34a" : "#dc2626", minWidth: 260 }}
        onClick={() => onDismiss(t.id)}
      >
        <span>{t.type === "success" ? "✅" : "❌"}</span>
        <span>{t.text}</span>
      </div>
    ))}
  </div>
);

// ── Event Create Modal ────────────────────────────────────────────────────────
interface EventModalProps {
  initial?: Partial<CreateEventPayload & { event_id?: string }>;
  onClose: () => void;
  onSave: (data: CreateEventPayload, eventId?: string) => Promise<void>;
}
const EventModal: React.FC<EventModalProps> = ({ initial, onClose, onSave }) => {
  const [form, setForm] = useState<CreateEventPayload>({
    title: initial?.title || "",
    date: initial?.date || "",
    location: initial?.location || "",
    capacity: initial?.capacity || undefined,
    category: initial?.category || "",
    credit_points: initial?.credit_points || undefined,
    description: initial?.description || "",
  });
  const [saving, setSaving] = useState(false);

  const handleSave = async () => {
    if (!form.title) return;
    setSaving(true);
    await onSave(form, (initial as any)?.event_id);
    setSaving(false);
  };

  return (
    <>
      <div className="fixed inset-0 z-50" style={{ background: "rgba(15,23,42,0.55)", backdropFilter: "blur(3px)" }} onClick={onClose} />
      <div
        className="fixed z-50 bg-white rounded-2xl shadow-2xl overflow-hidden flex flex-col"
        style={{ top: "50%", left: "50%", transform: "translate(-50%,-50%)", width: 540, maxHeight: "90vh", animation: "fadeScaleIn 0.2s ease-out" }}
      >
        <div className="flex items-center justify-between px-6 py-4 border-b flex-shrink-0" style={{ borderColor: "#e2e8f0" }}>
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl flex items-center justify-center" style={{ background: "linear-gradient(135deg,#0891b2,#7c3aed)" }}>
              <FontAwesomeIcon icon={faCalendarAlt} className="text-white text-sm" />
            </div>
            <div>
              <h2 className="font-bold text-slate-800 text-base">{initial?.title ? "Sửa sự kiện" : "Tạo sự kiện mới"}</h2>
              <p className="text-xs text-slate-400">Điền thông tin sự kiện bên dưới</p>
            </div>
          </div>
          <button onClick={onClose} className="w-8 h-8 rounded-lg flex items-center justify-center text-slate-400 hover:bg-slate-100 transition-all">
            <FontAwesomeIcon icon={faXmark} />
          </button>
        </div>
        <div className="overflow-y-auto flex-1 px-6 py-5">
          <div className="grid grid-cols-2 gap-4">
            {[
              { label: "Tên sự kiện *", key: "title", col: 2, placeholder: "VD: Workshop AI in Finance" },
              { label: "Ngày diễn ra", key: "date", col: 1, placeholder: "", type: "date" },
              { label: "Địa điểm", key: "location", col: 1, placeholder: "Hội trường A1" },
              { label: "Sức chứa (người)", key: "capacity", col: 1, placeholder: "200", type: "number" },
              { label: "Điểm rèn luyện", key: "credit_points", col: 1, placeholder: "3", type: "number" },
              { label: "Thể loại", key: "category", col: 2, placeholder: "AI/Tech, Kinh doanh, Kỹ năng mềm..." },
            ].map((f) => (
              <div key={f.key} className={`col-span-${f.col}`}>
                <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">{f.label}</label>
                <input
                  type={f.type || "text"}
                  placeholder={f.placeholder}
                  value={(form as any)[f.key] || ""}
                  onChange={(e) => setForm(p => ({ ...p, [f.key]: f.type === "number" ? Number(e.target.value) : e.target.value }))}
                  className="w-full px-3 py-2.5 text-sm rounded-xl outline-none"
                  style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
                  onFocus={(e) => (e.target.style.borderColor = "#0891b2")}
                  onBlur={(e) => (e.target.style.borderColor = "#e2e8f0")}
                />
              </div>
            ))}
            <div className="col-span-2">
              <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Mô tả</label>
              <textarea
                rows={3}
                placeholder="Mô tả chi tiết sự kiện..."
                value={form.description || ""}
                onChange={(e) => setForm(p => ({ ...p, description: e.target.value }))}
                className="w-full px-3 py-2.5 text-sm rounded-xl outline-none resize-none"
                style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
                onFocus={(e) => (e.target.style.borderColor = "#0891b2")}
                onBlur={(e) => (e.target.style.borderColor = "#e2e8f0")}
              />
            </div>
          </div>
        </div>
        <div className="px-6 py-4 border-t flex gap-3 flex-shrink-0" style={{ borderColor: "#e2e8f0" }}>
          <button
            onClick={handleSave}
            disabled={saving || !form.title}
            className="flex-1 py-2.5 rounded-xl text-white text-sm font-bold hover:opacity-90 disabled:opacity-50"
            style={{ background: "linear-gradient(135deg,#0891b2,#0284c7)" }}
          >
            <FontAwesomeIcon icon={faCheck} className="mr-2" />
            {saving ? "Đang lưu..." : (initial?.title ? "Lưu thay đổi" : "Tạo sự kiện")}
          </button>
          <button onClick={onClose} className="px-5 py-2.5 rounded-xl text-sm font-semibold hover:bg-slate-100" style={{ color: "#64748b", border: "1.5px solid #e2e8f0" }}>Hủy</button>
        </div>
      </div>
      <style>{`@keyframes fadeScaleIn{from{opacity:0;transform:translate(-50%,-50%) scale(0.92)}to{opacity:1;transform:translate(-50%,-50%) scale(1)}}`}</style>
    </>
  );
};

// ── Scholarship Create Modal ───────────────────────────────────────────────────
interface ScholarshipModalProps {
  initial?: Partial<CreateScholarshipPayload & { id?: string }>;
  onClose: () => void;
  onSave: (data: CreateScholarshipPayload, id?: string) => Promise<void>;
}
const ScholarshipModal: React.FC<ScholarshipModalProps> = ({ initial, onClose, onSave }) => {
  const [form, setForm] = useState<CreateScholarshipPayload>({
    title: initial?.title || "",
    provider: initial?.provider || "",
    amount: initial?.amount || "",
    description: initial?.description || "",
    deadline: initial?.deadline || "",
    gpa_required: initial?.gpa_required || undefined,
    category: initial?.category || "internal",
  });
  const [saving, setSaving] = useState(false);

  const handleSave = async () => {
    if (!form.title || !form.provider) return;
    setSaving(true);
    await onSave(form, (initial as any)?.id);
    setSaving(false);
  };

  return (
    <>
      <div className="fixed inset-0 z-50" style={{ background: "rgba(15,23,42,0.55)", backdropFilter: "blur(3px)" }} onClick={onClose} />
      <div
        className="fixed z-50 bg-white rounded-2xl shadow-2xl overflow-hidden flex flex-col"
        style={{ top: "50%", left: "50%", transform: "translate(-50%,-50%)", width: 540, maxHeight: "90vh", animation: "fadeScaleIn 0.2s ease-out" }}
      >
        <div className="flex items-center justify-between px-6 py-4 border-b flex-shrink-0" style={{ borderColor: "#e2e8f0" }}>
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl flex items-center justify-center" style={{ background: "linear-gradient(135deg,#db2777,#7c3aed)" }}>
              <FontAwesomeIcon icon={faGraduationCap} className="text-white text-sm" />
            </div>
            <div>
              <h2 className="font-bold text-slate-800 text-base">{initial?.title ? "Sửa học bổng" : "Thêm học bổng mới"}</h2>
              <p className="text-xs text-slate-400">Điền thông tin học bổng</p>
            </div>
          </div>
          <button onClick={onClose} className="w-8 h-8 rounded-lg flex items-center justify-center text-slate-400 hover:bg-slate-100 transition-all">
            <FontAwesomeIcon icon={faXmark} />
          </button>
        </div>
        <div className="overflow-y-auto flex-1 px-6 py-5">
          <div className="grid grid-cols-2 gap-4">
            {[
              { label: "Tên học bổng *", key: "title", col: 2, placeholder: "VD: Học bổng Khuyến khích học tập" },
              { label: "Nhà tài trợ *", key: "provider", col: 1, placeholder: "HVNH, VinGroup..." },
              { label: "Giá trị", key: "amount", col: 1, placeholder: "3,000,000đ/kỳ" },
              { label: "Hạn nộp", key: "deadline", col: 1, placeholder: "", type: "date" },
              { label: "GPA tối thiểu", key: "gpa_required", col: 1, placeholder: "3.2", type: "number" },
            ].map((f) => (
              <div key={f.key} className={`col-span-${f.col}`}>
                <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">{f.label}</label>
                <input
                  type={f.type || "text"}
                  placeholder={f.placeholder}
                  value={(form as any)[f.key] || ""}
                  onChange={(e) => setForm(p => ({ ...p, [f.key]: f.type === "number" ? Number(e.target.value) : e.target.value }))}
                  step={f.type === "number" ? "0.1" : undefined}
                  className="w-full px-3 py-2.5 text-sm rounded-xl outline-none"
                  style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
                  onFocus={(e) => (e.target.style.borderColor = "#db2777")}
                  onBlur={(e) => (e.target.style.borderColor = "#e2e8f0")}
                />
              </div>
            ))}
            <div className="col-span-2">
              <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Loại học bổng</label>
              <div className="flex gap-3">
                {[{ v: "internal", label: "Nội bộ HVNH" }, { v: "external", label: "Ngoài trường" }].map(opt => (
                  <button
                    key={opt.v}
                    onClick={() => setForm(p => ({ ...p, category: opt.v }))}
                    className="flex-1 py-2.5 rounded-xl text-sm font-semibold transition-all"
                    style={{
                      background: form.category === opt.v ? (opt.v === "internal" ? "#ede9fe" : "#ffedd5") : "#f8fafc",
                      color: form.category === opt.v ? (opt.v === "internal" ? "#6d28d9" : "#c2410c") : "#64748b",
                      border: `1.5px solid ${form.category === opt.v ? (opt.v === "internal" ? "#c4b5fd" : "#fed7aa") : "#e2e8f0"}`,
                    }}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>
            <div className="col-span-2">
              <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">Mô tả</label>
              <textarea
                rows={3}
                placeholder="Mô tả chi tiết học bổng..."
                value={form.description || ""}
                onChange={(e) => setForm(p => ({ ...p, description: e.target.value }))}
                className="w-full px-3 py-2.5 text-sm rounded-xl outline-none resize-none"
                style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
                onFocus={(e) => (e.target.style.borderColor = "#db2777")}
                onBlur={(e) => (e.target.style.borderColor = "#e2e8f0")}
              />
            </div>
          </div>
        </div>
        <div className="px-6 py-4 border-t flex gap-3 flex-shrink-0" style={{ borderColor: "#e2e8f0" }}>
          <button
            onClick={handleSave}
            disabled={saving || !form.title || !form.provider}
            className="flex-1 py-2.5 rounded-xl text-white text-sm font-bold hover:opacity-90 disabled:opacity-50"
            style={{ background: "linear-gradient(135deg,#db2777,#7c3aed)" }}
          >
            <FontAwesomeIcon icon={faCheck} className="mr-2" />
            {saving ? "Đang lưu..." : (initial?.title ? "Lưu thay đổi" : "Thêm học bổng")}
          </button>
          <button onClick={onClose} className="px-5 py-2.5 rounded-xl text-sm font-semibold hover:bg-slate-100" style={{ color: "#64748b", border: "1.5px solid #e2e8f0" }}>Hủy</button>
        </div>
      </div>
      <style>{`@keyframes fadeScaleIn{from{opacity:0;transform:translate(-50%,-50%) scale(0.92)}to{opacity:1;transform:translate(-50%,-50%) scale(1)}}`}</style>
    </>
  );
};

// ── Delete Confirm ────────────────────────────────────────────────────────────
const DeleteConfirmModal: React.FC<{
  title: string; onConfirm: () => void; onCancel: () => void;
}> = ({ title, onConfirm, onCancel }) => (
  <>
    <div className="fixed inset-0 z-50" style={{ background: "rgba(15,23,42,0.55)", backdropFilter: "blur(3px)" }} onClick={onCancel} />
    <div
      className="fixed z-50 bg-white rounded-2xl p-6 shadow-2xl"
      style={{ top: "50%", left: "50%", transform: "translate(-50%,-50%)", width: 420 }}
    >
      <div className="flex items-center gap-3 mb-4">
        <div className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0" style={{ background: "#fee2e2" }}>
          <FontAwesomeIcon icon={faTriangleExclamation} style={{ color: "#dc2626" }} />
        </div>
        <div>
          <div className="font-bold text-slate-800">Xác nhận xóa</div>
          <div className="text-xs text-slate-500 mt-0.5">Hành động này không thể hoàn tác</div>
        </div>
      </div>
      <p className="text-sm text-slate-600 mb-5">
        Bạn có chắc muốn xóa <strong className="text-slate-800">"{title}"</strong>?
      </p>
      <div className="flex gap-3">
        <button
          onClick={onConfirm}
          className="flex-1 py-2.5 rounded-xl text-white text-sm font-bold hover:opacity-90"
          style={{ background: "#dc2626" }}
        >
          Xóa
        </button>
        <button onClick={onCancel} className="flex-1 py-2.5 rounded-xl text-sm font-semibold hover:bg-slate-100" style={{ color: "#64748b", border: "1.5px solid #e2e8f0" }}>
          Hủy
        </button>
      </div>
    </div>
  </>
);

// ── Registrations Viewer ──────────────────────────────────────────────────────
const RegistrationsModal: React.FC<{
  type: "event" | "scholarship";
  targetId: string;
  targetTitle: string;
  onClose: () => void;
}> = ({ type, targetId, targetTitle, onClose }) => {
  const [data, setData] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        if (type === "event") {
          const res = await adminApi.getEventRegistrations();
          setData(res.filter(r => r.event_id === targetId || r.event_name === targetTitle));
        } else {
          const res = await adminApi.getScholarshipApplications();
          setData(res.filter(r => r.scholarship_id === targetId || r.scholarship_title === targetTitle));
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, [type, targetId, targetTitle]);

  return (
    <>
      <div className="fixed inset-0 z-50" style={{ background: "rgba(15,23,42,0.55)", backdropFilter: "blur(3px)" }} onClick={onClose} />
      <div className="fixed z-50 bg-white rounded-2xl shadow-2xl flex flex-col" style={{ top: "50%", left: "50%", transform: "translate(-50%,-50%)", width: 700, maxHeight: "80vh" }}>
        <div className="px-6 py-4 border-b flex items-center justify-between">
          <div>
            <h3 className="font-bold text-slate-800">Danh sách đăng ký</h3>
            <p className="text-xs text-slate-500">{targetTitle}</p>
          </div>
          <button onClick={onClose} className="w-8 h-8 rounded-lg flex items-center justify-center text-slate-400 hover:bg-slate-100"><FontAwesomeIcon icon={faXmark} /></button>
        </div>
        <div className="flex-1 overflow-y-auto p-6">
          {loading ? <div className="text-center py-10 text-slate-400">Đang tải...</div> : data.length === 0 ? <div className="text-center py-10 text-slate-400">Chưa có ai đăng ký.</div> : (
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-slate-500 border-b">
                  <th className="pb-2">Họ tên</th>
                  <th className="pb-2">Mã SV</th>
                  <th className="pb-2">Email/SĐT</th>
                  {type === "scholarship" && <th className="pb-2">GPA</th>}
                  <th className="pb-2 text-right">Ngày ĐK</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {data.map((r, i) => (
                  <tr key={i} className="hover:bg-slate-50">
                    <td className="py-3 font-medium text-slate-700">{r.ho_va_ten || r.full_name}</td>
                    <td className="py-3">{r.ma_sinh_vien || r.student_id}</td>
                    <td className="py-3">
                      <div className="text-xs">{r.email}</div>
                      <div className="text-xs text-slate-400">{r.so_dien_thoai || r.phone}</div>
                    </td>
                    {type === "scholarship" && <td className="py-3 font-bold text-blue-600">{r.gpa || "—"}</td>}
                    <td className="py-3 text-right text-xs text-slate-400">{new Date(r.created_at).toLocaleDateString("vi-VN")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </>
  );
};

// ── Main ──────────────────────────────────────────────────────────────────────
const EventsManagement: React.FC = () => {
  const [subTab, setSubTab] = useState<SubTab>("events");
  const [search, setSearch] = useState("");
  const [searchInput, setSearchInput] = useState("");

  // Events state
  const [events, setEvents] = useState<EventItem[]>([]);
  const [eventsTotal, setEventsTotal] = useState(0);
  const [eventsLoading, setEventsLoading] = useState(true);

  // Scholarships state
  const [scholarships, setScholarships] = useState<ScholarshipItem[]>([]);
  const [scholarshipsTotal, setScholarshipsTotal] = useState(0);
  const [scholarshipsLoading, setScholarshipsLoading] = useState(true);

  // Modals
  const [showEventModal, setShowEventModal] = useState(false);
  const [editingEvent, setEditingEvent] = useState<EventItem | null>(null);
  const [showScholarshipModal, setShowScholarshipModal] = useState(false);
  const [editingScholarship, setEditingScholarship] = useState<ScholarshipItem | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<{ type: "event" | "scholarship"; id: string; title: string } | null>(null);
  const [viewReg, setViewReg] = useState<{ type: "event" | "scholarship"; id: string; title: string } | null>(null);

  // Toasts
  const [toasts, setToasts] = useState<ToastMsg[]>([]);
  const toastCounterRef = useRef(0);

  const addToast = (type: "success" | "error", text: string) => {
    const id = ++toastCounterRef.current;
    setToasts(p => [...p, { id, type, text }]);
    setTimeout(() => setToasts(p => p.filter(t => t.id !== id)), 3500);
  };

  // Search debounce
  const searchTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const handleSearchInput = (val: string) => {
    setSearchInput(val);
    if (searchTimer.current) clearTimeout(searchTimer.current);
    searchTimer.current = setTimeout(() => setSearch(val), 350);
  };

  // ── Fetch Events ──────────────────────────────────────────────────────────
  const fetchEvents = useCallback(async () => {
    setEventsLoading(true);
    try {
      const res = await adminApi.getEvents({ search, page_size: 20 });
      setEvents(res.items);
      setEventsTotal(res.total);
    } catch (err: any) {
      addToast("error", `Lỗi tải sự kiện: ${err.message}`);
    } finally {
      setEventsLoading(false);
    }
  }, [search]);

  // ── Fetch Scholarships ────────────────────────────────────────────────────
  const fetchScholarships = useCallback(async () => {
    setScholarshipsLoading(true);
    try {
      const res = await adminApi.getScholarships({ search });
      setScholarships(res.items);
      setScholarshipsTotal(res.total);
    } catch (err: any) {
      addToast("error", `Lỗi tải học bổng: ${err.message}`);
    } finally {
      setScholarshipsLoading(false);
    }
  }, [search]);

  useEffect(() => { fetchEvents(); }, [fetchEvents]);
  useEffect(() => { fetchScholarships(); }, [fetchScholarships]);

  // ── Event CRUD ────────────────────────────────────────────────────────────
  const handleSaveEvent = async (data: CreateEventPayload, eventId?: string) => {
    try {
      if (eventId) {
        await adminApi.updateEvent(eventId, data);
        addToast("success", "Đã cập nhật sự kiện!");
      } else {
        await adminApi.createEvent(data);
        addToast("success", "Đã tạo sự kiện mới!");
      }
      setShowEventModal(false);
      setEditingEvent(null);
      fetchEvents();
    } catch (err: any) {
      addToast("error", `Lỗi: ${err.message}`);
    }
  };

  // ── Scholarship CRUD ──────────────────────────────────────────────────────
  const handleSaveScholarship = async (data: CreateScholarshipPayload, id?: string) => {
    try {
      if (id) {
        await adminApi.updateScholarship(id, data);
        addToast("success", "Đã cập nhật học bổng!");
      } else {
        await adminApi.createScholarship(data);
        addToast("success", "Đã thêm học bổng mới!");
      }
      setShowScholarshipModal(false);
      setEditingScholarship(null);
      fetchScholarships();
    } catch (err: any) {
      addToast("error", `Lỗi: ${err.message}`);
    }
  };

  // ── Delete ────────────────────────────────────────────────────────────────
  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      if (deleteTarget.type === "event") {
        await adminApi.deleteEvent(deleteTarget.id);
        addToast("success", `Đã xóa sự kiện: ${deleteTarget.title}`);
        fetchEvents();
      } else {
        await adminApi.deleteScholarship(deleteTarget.id);
        addToast("success", `Đã xóa học bổng: ${deleteTarget.title}`);
        fetchScholarships();
      }
      setDeleteTarget(null);
    } catch (err: any) {
      addToast("error", `Lỗi xóa: ${err.message}`);
    }
  };

  const loading = subTab === "events" ? eventsLoading : scholarshipsLoading;

  return (
    <div className="p-6 min-h-screen" style={{ background: "#f0f2f5" }}>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ background: "linear-gradient(135deg,#0891b2,#7c3aed)" }}>
            <FontAwesomeIcon icon={subTab === "events" ? faCalendarAlt : faGraduationCap} className="text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-800">Học bổng & Sự kiện</h1>
            <p className="text-xs text-slate-500">Quản lý sự kiện và chương trình học bổng</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => subTab === "events" ? fetchEvents() : fetchScholarships()}
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold transition-all"
            style={{ background: "#fff", border: "1px solid #e2e8f0", color: "#64748b" }}
          >
            <FontAwesomeIcon icon={faRotateRight} className={`text-xs ${loading ? "animate-spin" : ""}`} />
          </button>
          <button
            onClick={() => {
              if (subTab === "events") { setEditingEvent(null); setShowEventModal(true); }
              else { setEditingScholarship(null); setShowScholarshipModal(true); }
            }}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl text-white text-sm font-semibold shadow-sm hover:opacity-90 active:scale-95 transition-all"
            style={{ background: "linear-gradient(135deg,#0891b2,#0284c7)" }}
          >
            <FontAwesomeIcon icon={faPlus} />
            {subTab === "events" ? "Tạo sự kiện" : "Thêm học bổng"}
          </button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-4 mb-5">
        {subTab === "events" && [
          { label: "Tổng sự kiện",  value: eventsTotal,                                             bg: "#eff6ff", color: "#3b82f6", icon: faCalendarAlt   },
          { label: "Sắp diễn ra",  value: events.filter(e => e.status === "upcoming").length,        bg: "#dbeafe", color: "#1d4ed8", icon: faClock         },
          { label: "Đang diễn ra", value: events.filter(e => e.status === "ongoing").length,          bg: "#dcfce7", color: "#16a34a", icon: faCalendarCheck },
          { label: "Tổng đăng ký", value: events.reduce((s, e) => s + (e.registered || 0), 0),       bg: "#faf5ff", color: "#7c3aed", icon: faUsers         },
        ].map((s, i) => (
          <div key={i} className="bg-white rounded-2xl p-4 flex items-center gap-3" style={{ border: "1px solid #e2e8f0" }}>
            <div className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0" style={{ background: s.bg }}>
              <FontAwesomeIcon icon={s.icon} style={{ color: s.color }} />
            </div>
            <div>
              <div className="text-xs text-slate-500">{s.label}</div>
              {eventsLoading ? <Skeleton className="h-6 w-10 mt-1" /> : <div className="text-xl font-bold text-slate-800">{s.value.toLocaleString("vi-VN")}</div>}
            </div>
          </div>
        ))}
        {subTab === "scholarships" && [
          { label: "Tổng học bổng", value: scholarshipsTotal,                                          bg: "#eff6ff", color: "#3b82f6", icon: faGraduationCap },
          { label: "Đang mở",       value: scholarships.filter(s => s.status === "open").length,       bg: "#dcfce7", color: "#16a34a", icon: faToggleOn      },
          { label: "Nội bộ HVNH",   value: scholarships.filter(s => s.category === "internal").length, bg: "#ede9fe", color: "#6d28d9", icon: faTag           },
          { label: "Tổng đơn nộp",  value: scholarships.reduce((s, e) => s + (e.applicants || 0), 0), bg: "#faf5ff", color: "#7c3aed", icon: faUsers         },
        ].map((s, i) => (
          <div key={i} className="bg-white rounded-2xl p-4 flex items-center gap-3" style={{ border: "1px solid #e2e8f0" }}>
            <div className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0" style={{ background: s.bg }}>
              <FontAwesomeIcon icon={s.icon} style={{ color: s.color }} />
            </div>
            <div>
              <div className="text-xs text-slate-500">{s.label}</div>
              {scholarshipsLoading ? <Skeleton className="h-6 w-10 mt-1" /> : <div className="text-xl font-bold text-slate-800">{s.value.toLocaleString("vi-VN")}</div>}
            </div>
          </div>
        ))}
      </div>

      {/* Table container */}
      <div className="bg-white rounded-2xl mb-4 overflow-hidden" style={{ border: "1px solid #e2e8f0" }}>
        {/* Sub-tabs + search */}
        <div className="flex items-center justify-between px-5 py-3 border-b" style={{ borderColor: "#f1f5f9" }}>
          <div className="flex items-center gap-1 rounded-xl p-1" style={{ background: "#f1f5f9" }}>
            {([
              { key: "events",       label: "🗓️ Sự kiện",  count: eventsTotal      },
              { key: "scholarships", label: "🎓 Học bổng", count: scholarshipsTotal },
            ] as const).map(t => (
              <button
                key={t.key}
                onClick={() => { setSubTab(t.key as SubTab); setSearch(""); setSearchInput(""); }}
                className="px-4 py-1.5 rounded-lg text-sm font-semibold transition-all"
                style={{ background: subTab === t.key ? "#0891b2" : "transparent", color: subTab === t.key ? "#fff" : "#64748b" }}
              >
                {t.label}
                <span className="ml-1.5 text-xs opacity-70">({t.count})</span>
              </button>
            ))}
          </div>
          <div className="relative">
            <FontAwesomeIcon icon={faMagnifyingGlass} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-xs" />
            <input
              type="text"
              placeholder="Tìm kiếm..."
              value={searchInput}
              onChange={e => handleSearchInput(e.target.value)}
              className="pl-8 pr-4 py-2 text-sm rounded-xl outline-none w-56"
              style={{ border: "1.5px solid #e2e8f0", color: "#334155" }}
              onFocus={e => (e.target.style.borderColor = "#0891b2")}
              onBlur={e => (e.target.style.borderColor = "#e2e8f0")}
            />
          </div>
        </div>

        {/* Events Table */}
        {subTab === "events" && (
          <table className="w-full">
            <thead>
              <tr style={{ background: "#f8fafc", borderBottom: "1px solid #e2e8f0" }}>
                {["Sự kiện", "Ngày", "Địa điểm", "Đăng ký", "Điểm RL", "Trạng thái", ""].map(h => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider" style={{ color: "#64748b" }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {eventsLoading ? (
                Array.from({ length: 6 }).map((_, i) => (
                  <tr key={i} className="border-b" style={{ borderColor: "#f1f5f9" }}>
                    {Array.from({ length: 7 }).map((__, j) => (
                      <td key={j} className="px-4 py-3"><Skeleton className="h-4 w-full rounded" /></td>
                    ))}
                  </tr>
                ))
              ) : events.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-12 text-center text-sm text-slate-400">
                    Chưa có sự kiện nào. Hãy tạo sự kiện đầu tiên!
                  </td>
                </tr>
              ) : (
                events.map(ev => {
                  const st = STATUS_EVENT[ev.status] || STATUS_EVENT.ended;
                  return (
                    <tr key={ev.id} className="border-b hover:bg-slate-50 transition-colors" style={{ borderColor: "#f1f5f9" }}>
                      <td className="px-4 py-3">
                        <div className="font-semibold text-sm text-slate-700">{ev.title}</div>
                        {ev.category && (
                          <span className="text-xs px-2 py-0.5 rounded-full" style={{ background: "#f1f5f9", color: "#64748b" }}>{ev.category}</span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-sm text-slate-500">
                        <FontAwesomeIcon icon={faClock} className="mr-1 text-xs" />
                        {ev.date ? new Date(ev.date).toLocaleDateString("vi-VN") : "—"}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-500">
                        {ev.location && <><FontAwesomeIcon icon={faMapMarkerAlt} className="mr-1" />{ev.location}</>}
                        {!ev.location && "—"}
                      </td>
                      <td className="px-4 py-3" style={{ minWidth: 120 }}>
                        <div className="flex items-center justify-between mb-1">
                          <div className="text-xs font-semibold text-slate-600">{ev.registered}/{ev.capacity}</div>
                          <button 
                            onClick={() => setViewReg({ type: "event", id: ev.event_id, title: ev.title })}
                            className="text-[10px] bg-slate-100 hover:bg-slate-200 text-slate-600 px-1.5 py-0.5 rounded transition-all"
                          >
                            Xem DS
                          </button>
                        </div>
                        <ProgressBar value={ev.registered} max={ev.capacity} color={ev.registered >= ev.capacity ? "#dc2626" : "#0891b2"} />
                      </td>
                      <td className="px-4 py-3">
                        <span className="text-sm font-bold" style={{ color: "#7c3aed" }}>+{ev.credit_points || 0}</span>
                        <span className="text-xs text-slate-400 ml-1">điểm</span>
                      </td>
                      <td className="px-4 py-3">
                        <span className="text-xs font-semibold px-2.5 py-1 rounded-full" style={{ background: st.bg, color: st.color }}>{st.label}</span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-1">
                          <button
                            onClick={() => { setEditingEvent(ev); setShowEventModal(true); }}
                            className="w-7 h-7 rounded-lg flex items-center justify-center hover:bg-amber-50 transition-all"
                            style={{ color: "#f59e0b" }}
                          >
                            <FontAwesomeIcon icon={faPencil} className="text-xs" />
                          </button>
                          <button
                            onClick={() => setDeleteTarget({ type: "event", id: ev.event_id, title: ev.title })}
                            className="w-7 h-7 rounded-lg flex items-center justify-center hover:bg-red-50 transition-all"
                            style={{ color: "#dc2626" }}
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
        )}

        {/* Scholarships Table */}
        {subTab === "scholarships" && (
          <table className="w-full">
            <thead>
              <tr style={{ background: "#f8fafc", borderBottom: "1px solid #e2e8f0" }}>
                {["Học bổng", "Nhà tài trợ", "Giá trị", "Hạn nộp", "GPA tối thiểu", "Đơn đã nộp", "Trạng thái", ""].map(h => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-semibold uppercase tracking-wider" style={{ color: "#64748b" }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {scholarshipsLoading ? (
                Array.from({ length: 6 }).map((_, i) => (
                  <tr key={i} className="border-b" style={{ borderColor: "#f1f5f9" }}>
                    {Array.from({ length: 8 }).map((__, j) => (
                      <td key={j} className="px-4 py-3"><Skeleton className="h-4 w-full rounded" /></td>
                    ))}
                  </tr>
                ))
              ) : scholarships.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-12 text-center text-sm text-slate-400">
                    Chưa có học bổng nào. Hãy thêm học bổng đầu tiên!
                  </td>
                </tr>
              ) : (
                scholarships.map(sc => {
                  const st = STATUS_SCHOLARSHIP[sc.status] || STATUS_SCHOLARSHIP.draft;
                  const cat = CAT_SCHOLARSHIP[sc.category] || { label: sc.category, bg: "#f1f5f9", color: "#64748b" };
                  const isExpired = sc.deadline && new Date(sc.deadline) < new Date();
                  return (
                    <tr key={sc.id} className="border-b hover:bg-slate-50 transition-colors" style={{ borderColor: "#f1f5f9" }}>
                      <td className="px-4 py-3">
                        <div className="font-semibold text-sm text-slate-700">{sc.title}</div>
                        <span className="text-xs font-semibold px-2 py-0.5 rounded-full mt-0.5 inline-block" style={{ background: cat.bg, color: cat.color }}>{cat.label}</span>
                      </td>
                      <td className="px-4 py-3 text-sm text-slate-600">{sc.provider}</td>
                      <td className="px-4 py-3">
                        <span className="text-sm font-bold" style={{ color: "#16a34a" }}>{sc.amount || "—"}</span>
                      </td>
                      <td className="px-4 py-3 text-sm text-slate-500">
                        {isExpired ? (
                          <span className="text-xs font-semibold" style={{ color: "#dc2626" }}>⚠️ Đã hết hạn</span>
                        ) : sc.deadline ? (
                          new Date(sc.deadline).toLocaleDateString("vi-VN")
                        ) : "—"}
                      </td>
                      <td className="px-4 py-3">
                        <span className="text-sm font-bold text-slate-700">≥ {sc.gpa_required || "—"}</span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-semibold" style={{ color: "#0891b2" }}>{sc.applicants || 0} đơn</span>
                          <button 
                            onClick={() => setViewReg({ type: "scholarship", id: sc.id, title: sc.title })}
                            className="text-[10px] bg-slate-100 hover:bg-slate-200 text-slate-600 px-1.5 py-0.5 rounded transition-all"
                          >
                            Xem DS
                          </button>
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <span className="text-xs font-semibold px-2.5 py-1 rounded-full" style={{ background: st.bg, color: st.color }}>{st.label}</span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-1">
                          <button
                            onClick={() => { setEditingScholarship(sc); setShowScholarshipModal(true); }}
                            className="w-7 h-7 rounded-lg flex items-center justify-center hover:bg-amber-50 transition-all"
                            style={{ color: "#f59e0b" }}
                          >
                            <FontAwesomeIcon icon={faPencil} className="text-xs" />
                          </button>
                          <button
                            onClick={() => setDeleteTarget({ type: "scholarship", id: sc.id, title: sc.title })}
                            className="w-7 h-7 rounded-lg flex items-center justify-center hover:bg-red-50 transition-all"
                            style={{ color: "#dc2626" }}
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
        )}
      </div>

      {/* Modals */}
      {showEventModal && (
        <EventModal
          initial={editingEvent ? {
            event_id: editingEvent.event_id,
            title: editingEvent.title,
            date: editingEvent.date || "",
            location: editingEvent.location || "",
            capacity: editingEvent.capacity,
            category: editingEvent.category,
            credit_points: editingEvent.credit_points,
            description: editingEvent.description || "",
          } : undefined}
          onClose={() => { setShowEventModal(false); setEditingEvent(null); }}
          onSave={handleSaveEvent}
        />
      )}

      {showScholarshipModal && (
        <ScholarshipModal
          initial={editingScholarship ? {
            id: editingScholarship.id,
            title: editingScholarship.title,
            provider: editingScholarship.provider,
            amount: editingScholarship.amount || "",
            description: editingScholarship.description || "",
            deadline: editingScholarship.deadline || "",
            gpa_required: editingScholarship.gpa_required,
            category: editingScholarship.category,
          } : undefined}
          onClose={() => { setShowScholarshipModal(false); setEditingScholarship(null); }}
          onSave={handleSaveScholarship}
        />
      )}

      {deleteTarget && (
        <DeleteConfirmModal
          title={deleteTarget.title}
          onConfirm={handleDelete}
          onCancel={() => setDeleteTarget(null)}
        />
      )}

      {viewReg && (
        <RegistrationsModal
          type={viewReg.type}
          targetId={viewReg.id}
          targetTitle={viewReg.title}
          onClose={() => setViewReg(null)}
        />
      )}

      <Toast toasts={toasts} onDismiss={(id) => setToasts(p => p.filter(t => t.id !== id))} />
    </div>
  );
};

export default EventsManagement;
