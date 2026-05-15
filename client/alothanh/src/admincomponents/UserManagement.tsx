import React, { useState, useEffect, useCallback, useRef } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faUsers, faUserGraduate, faUserShield, faCheckCircle,
  faPlus, faArrowTrendUp, faFileExport, faFileImport, faDownload, faUpload
} from "@fortawesome/free-solid-svg-icons";

// Types
import * as XLSX from 'xlsx';
import { User, UserFilters as IUserFilters, CreateUserPayload } from "../types/user";
import adminApi from "../apis/adminApi";

// Sub-components — absolute path to avoid TS module resolution cache
import UserFilterBar from "../admincomponents/UserFilters";
import UserDataTable from "../admincomponents/UserTable";
import UserEditDrawer from "../admincomponents/UserDrawer";
import UserDeleteModal from "../admincomponents/DeleteConfirmModal";
import UserCreateModal from "../admincomponents/CreateUserModal";

// ── Stat Card ────────────────────────────────────────────────────────────────
interface StatCardProps {
  icon: any; label: string; value: string | number;
  delta?: string; iconBg: string; iconColor: string;
}
const StatCard: React.FC<StatCardProps> = ({ icon, label, value, delta, iconBg, iconColor }) => (
  <div
    className="bg-white rounded-2xl p-5 flex items-center gap-4 shadow-sm"
    style={{ border: "1px solid #e2e8f0" }}
  >
    <div
      className="w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0"
      style={{ background: iconBg }}
    >
      <FontAwesomeIcon icon={icon} style={{ color: iconColor, fontSize: "1.1rem" }} />
    </div>
    <div className="min-w-0">
      <div className="text-xs text-slate-500 font-medium uppercase tracking-wider truncate">{label}</div>
      <div className="text-2xl font-bold text-slate-800 leading-tight">
        {typeof value === "number" ? value.toLocaleString("vi-VN") : value}
      </div>
      {delta && (
        <div className="flex items-center gap-1 mt-0.5">
          <FontAwesomeIcon icon={faArrowTrendUp} style={{ color: "#16a34a", fontSize: "0.65rem" }} />
          <span className="text-xs font-semibold" style={{ color: "#16a34a" }}>{delta}</span>
        </div>
      )}
    </div>
  </div>
);

// ── Toast ─────────────────────────────────────────────────────────────────────
export interface ToastMsg { id: number; type: "success" | "error"; text: string; }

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

// ── Main Component ────────────────────────────────────────────────────────────
const UserManagement: React.FC = () => {
  const [filters, setFilters] = useState<IUserFilters>({
    search: "", role: "all", is_active: null, major_code: "", page: 1, page_size: 20,
  });
  const [users, setUsers] = useState<User[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);

  // Real totals from overview API
  const [globalStats, setGlobalStats] = useState({ total: 0, active: 0, students: 0, admins: 0 });

  const [drawerUser, setDrawerUser] = useState<User | null>(null);
  const [drawerMode, setDrawerMode] = useState<"view" | "edit">("view");
  const [deleteTarget, setDeleteTarget] = useState<User | null>(null);
  const [showCreateModal, setShowCreateModal] = useState(false);

  const [toasts, setToasts] = useState<ToastMsg[]>([]);
  const toastCounter = useRef(0);
  const searchTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const addToast = (type: "success" | "error", text: string) => {
    const id = ++toastCounter.current;
    setToasts((prev) => [...prev, { id, type, text }]);
    setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), 3500);
  };

  const handleSearchChange = (val: string) => {
    if (searchTimer.current) clearTimeout(searchTimer.current);
    searchTimer.current = setTimeout(() => {
      setFilters((f) => ({ ...f, search: val, page: 1 }));
    }, 300);
  };

  const fetchUsers = useCallback(async () => {
    setLoading(true);
    try {
      const res = await adminApi.getUsers(filters);
      setUsers(res.items);
      setTotal(res.total);
    } catch (err: any) {
      addToast("error", `Lỗi tải danh sách: ${err.message}`);
    } finally {
      setLoading(false);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filters]);

  useEffect(() => { fetchUsers(); }, [fetchUsers]);

  // Fetch global stats from overview (real totals across all pages)
  useEffect(() => {
    adminApi.getOverview().then(data => {
      setGlobalStats({
        total: data.users.total,
        active: data.users.active,
        students: data.users.students,
        admins: data.users.admins,
      });
    }).catch(() => {});
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [users]); // refresh after any user mutation

  const totalPages = Math.ceil(total / filters.page_size);

  const handleSaveUser = async (id: string, data: any) => {
    try {
      await adminApi.updateUser(id, data);
      addToast("success", "Cập nhật người dùng thành công!");
      setDrawerUser(null);
      fetchUsers();
    } catch (err: any) {
      addToast("error", `Lỗi cập nhật: ${err.message}`);
    }
  };

  const handleDeleteUser = async (user: User) => {
    try {
      // hard=true → xóa vĩnh viễn khỏi DB (không chỉ soft-delete)
      await adminApi.deleteUser(user.id, true);
      addToast("success", `Đã xóa người dùng ${user.full_name}`);
      setDeleteTarget(null);
      fetchUsers();
    } catch (err: any) {
      addToast("error", `Lỗi xóa: ${err.message}`);
    }
  };

  const handleCreateUser = async (data: any) => {
    try {
      await adminApi.createUser(data);
      addToast("success", "Tạo người dùng thành công!");
      setShowCreateModal(false);
      fetchUsers();
    } catch (err: any) {
      addToast("error", `Lỗi tạo: ${err.message}`);
    }
  };

  const handleExportCSV = async () => {
    try {
      setLoading(true);
      let allUsers: any[] = [];
      let currentPage = 1;
      let hasMore = true;
      while (hasMore) {
        const res = await adminApi.getUsers({ ...filters, page: currentPage, page_size: 100 });
        allUsers = [...allUsers, ...res.items];
        if (currentPage >= (res as any).total_pages || res.items.length === 0) {
          hasMore = false;
        } else {
          currentPage++;
        }
      }
      
      const headers = ["Họ và tên", "Email", "Vai trò", "Mã SV/NV", "SĐT", "Năm học", "Ngành", "Phòng ban", "Ngày tạo"];
      const rows = allUsers.map(u => [
        `"${u.full_name || ''}"`,
        `"${u.email || ''}"`,
        `"${u.role || ''}"`,
        `"${u.student_id || ''}"`,
        `"${u.phone || ''}"`,
        `"${u.year || ''}"`,
        `"${u.major_code || ''}"`,
        `"${u.faculty || ''}"`,
        `"${u.created_at || ''}"`
      ]);
      const csvContent = "\uFEFF" + [headers.join(","), ...rows.map(e => e.join(","))].join("\n");
      const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `DanhSachNguoiDung_${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      addToast("success", "Xuất file CSV thành công!");
    } catch (err: any) {
      addToast("error", "Lỗi xuất CSV: " + (typeof err.message === 'string' ? err.message : JSON.stringify(err.message)));
    } finally {
      setLoading(false);
    }
  };

  const fileInputRef = useRef<HTMLInputElement>(null);
  const handleImportCSV = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      const isExcel = file.name.endsWith('.xlsx') || file.name.endsWith('.xls');
      const reader = new FileReader();
      
      reader.onload = async (event) => {
        try {
          let lines: string[] = [];
          
          if (isExcel) {
            const data = new Uint8Array(event.target?.result as ArrayBuffer);
            const workbook = XLSX.read(data, { type: 'array' });
            const firstSheetName = workbook.SheetNames[0];
            const worksheet = workbook.Sheets[firstSheetName];
            // Chuyển sang CSV string để tận dụng logic có sẵn
            const csvData = XLSX.utils.sheet_to_csv(worksheet);
            lines = csvData.split('\n').filter(l => l.trim().length > 0);
          } else {
            const text = event.target?.result as string;
            const cleanText = text.replace(/^\uFEFF/, '');
            lines = cleanText.split('\n').filter(l => l.trim().length > 0);
          }

          if (lines.length < 2) {
            addToast("error", "File không có dữ liệu hoặc sai định dạng.");
            return;
          }
        setLoading(true);
        let successCount = 0;
        let failCount = 0;
        
        // Kiểm tra dấu phân cách là phẩy hay chấm phẩy (Excel VN)
        const separator = lines[0].includes(';') ? ';' : ',';
        const regex = new RegExp(`${separator}(?=(?:(?:[^"]*"){2})*[^"]*$)`);
        
        let firstErrorMsg = "";
        // Hàng 0 là Header
        // Cấu trúc mong đợi: Họ Tên, Email, Mật khẩu, Mã SV, SĐT, Vai trò, Năm học, Ngành, Phòng ban
        for (let i = 1; i < lines.length; i++) {
          const row = lines[i].split(regex).map(c => c.trim().replace(/^"|"$/g, ''));
          
          let parsedYear = parseInt(row[6]?.replace(/\D/g, ''));
          
          const payload: any = {
            full_name: row[0],
            email: row[1]?.replace(/\s/g, ''),
            password: row[2],
            student_id: row[3] ? row[3].replace(/\s/g, '') : undefined,
            phone: row[4] ? row[4].replace(/\s/g, '') : undefined,
            role: row[5] && row[5].trim().toLowerCase() === "admin" ? "admin" : "student",
            year: (parsedYear >= 1 && parsedYear <= 6) ? parsedYear : undefined,
            major_code: row[7] || undefined,
            faculty: row[8] || undefined
          };
          // Xóa các trường undefined để không gửi lên API nếu trống
          Object.keys(payload).forEach(key => payload[key] === undefined && delete payload[key]);
          
          if (!payload.full_name || !payload.email || !payload.password) {
            failCount++;
            continue;
          }
          
          try {
            await adminApi.createUser(payload);
            successCount++;
          } catch(err: any) {
            console.error("Lỗi tạo user dòng", i, payload, err.message);
            if (!firstErrorMsg) firstErrorMsg = err.message;
            failCount++;
          }
        }
        console.log("Import result:", successCount, failCount);
        addToast(failCount > 0 ? "error" : "success", `Nhập hoàn tất: ${successCount} thành công, ${failCount} thất bại. ${firstErrorMsg ? 'Lỗi: ' + firstErrorMsg : ''}`);
        fetchUsers();
      } catch (err: any) {
        addToast("error", "Lỗi xử lý file: " + (typeof err.message === 'string' ? err.message : JSON.stringify(err.message)));
      } finally {
        setLoading(false);
        if (fileInputRef.current) fileInputRef.current.value = "";
      }
    };
    if (isExcel) reader.readAsArrayBuffer(file);
    else reader.readAsText(file);
    }
  };

  return (
    <div className="p-6 min-h-screen" style={{ background: "#f0f2f5" }}>
      {/* ── Page Header ── */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div
            className="w-10 h-10 rounded-xl flex items-center justify-center"
            style={{ background: "linear-gradient(135deg,#0891b2,#7c3aed)" }}
          >
            <FontAwesomeIcon icon={faUsers} className="text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-800">Quản lý Người dùng</h1>
            <p className="text-xs text-slate-500">Quản lý tài khoản sinh viên và admin</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <input 
            type="file" 
            accept=".csv,.xlsx,.xls" 
            ref={fileInputRef} 
            onChange={handleImportCSV} 
            className="hidden" 
            id="csv-upload"
          />
          <button
            onClick={() => document.getElementById("csv-upload")?.click()}
            className="flex items-center gap-2 px-3 py-2.5 rounded-xl text-slate-600 text-sm font-semibold shadow-sm transition-all hover:bg-slate-50 active:scale-95 border"
            style={{ borderColor: "#e2e8f0", background: "#fff" }}
            title="CSV cấu trúc: Họ Tên, Email, Mật khẩu, Mã SV, SĐT, Vai trò, Năm học, Ngành, Phòng ban"
          >
            <FontAwesomeIcon icon={faUpload} />
            <span className="hidden sm:inline">Nhập CSV</span>
          </button>
          
          <button
            onClick={handleExportCSV}
            className="flex items-center gap-2 px-3 py-2.5 rounded-xl text-slate-600 text-sm font-semibold shadow-sm transition-all hover:bg-slate-50 active:scale-95 border"
            style={{ borderColor: "#e2e8f0", background: "#fff" }}
          >
            <FontAwesomeIcon icon={faDownload} />
            <span className="hidden sm:inline">Xuất CSV</span>
          </button>

          <button
            onClick={() => setShowCreateModal(true)}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl text-white text-sm font-semibold shadow-sm transition-all hover:opacity-90 active:scale-95 ml-1"
            style={{ background: "linear-gradient(135deg,#0891b2,#0284c7)" }}
          >
            <FontAwesomeIcon icon={faPlus} />
            Thêm
          </button>
        </div>
      </div>

      {/* ── Stat Cards ── */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard icon={faUsers}        label="Tổng người dùng" value={globalStats.total}    iconBg="#eff6ff" iconColor="#3b82f6" />
        <StatCard icon={faUserGraduate} label="Sinh viên"       value={globalStats.students} iconBg="#f0fdf4" iconColor="#16a34a" />
        <StatCard icon={faUserShield}   label="Admin"           value={globalStats.admins}   iconBg="#faf5ff" iconColor="#7c3aed" />
        <StatCard icon={faCheckCircle}  label="Đang hoạt động"  value={globalStats.active}   delta="Toàn hệ thống" iconBg="#ecfdf5" iconColor="#059669" />
      </div>

      {/* ── Filters ── */}
      <UserFilterBar
        filters={filters}
        onSearchChange={handleSearchChange}
        onFilterChange={(key, val) => setFilters((f) => ({ ...f, [key]: val, page: 1 }))}
        total={total}
      />

      {/* ── Table ── */}
      <UserDataTable
        users={users}
        loading={loading}
        onView={(u) => { setDrawerUser(u); setDrawerMode("view"); }}
        onEdit={(u) => { setDrawerUser(u); setDrawerMode("edit"); }}
        onDelete={(u) => setDeleteTarget(u)}
        currentPage={filters.page}
        totalPages={totalPages}
        onPageChange={(p) => setFilters((f) => ({ ...f, page: p }))}
        total={total}
        pageSize={filters.page_size}
      />

      {/* ── Drawers & Modals ── */}
      {drawerUser && (
        <UserEditDrawer
          user={drawerUser}
          mode={drawerMode}
          onClose={() => setDrawerUser(null)}
          onSave={handleSaveUser}
          onSwitchEdit={() => setDrawerMode("edit")}
        />
      )}

      {deleteTarget && (
        <UserDeleteModal
          user={deleteTarget}
          onConfirm={() => handleDeleteUser(deleteTarget)}
          onCancel={() => setDeleteTarget(null)}
        />
      )}

      {showCreateModal && (
        <UserCreateModal
          onClose={() => setShowCreateModal(false)}
          onSave={handleCreateUser}
        />
      )}

      <Toast toasts={toasts} onDismiss={(id) => setToasts((p) => p.filter((t) => t.id !== id))} />
    </div>
  );
};

export default UserManagement;