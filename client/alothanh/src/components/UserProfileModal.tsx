import React, { useEffect, useState } from "react";

interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  role: string;
  student_id: string | null;
  major_code: string | null;
  faculty: string | null;
  avatar_url: string | null;
  is_active: boolean;
  year?: number | null;
  phone?: string | null;
}

interface UserProfileModalProps {
  isOpen: boolean;
  onClose: () => void;
}

const ROLE_LABELS: Record<string, string> = {
  student: "Sinh viên",
  admin: "Quản trị viên",
  staff: "Nhân viên",
};

const MAJOR_LABELS: Record<string, string> = {
  TCNH: "Tài chính – Ngân hàng",
  KETOAN: "Kế toán",
  QTKD: "Quản trị Kinh doanh",
  KTQT: "Kinh tế Quốc tế",
  HTTTQL: "Hệ thống Thông tin Quản lý",
  CNTT: "Công nghệ Thông tin",
  NGANHANG: "Ngân hàng",
  TCDC: "Tài chính Doanh nghiệp",
  LDQL: "Luật & Quản lý",
};

const UserProfileModal: React.FC<UserProfileModalProps> = ({ isOpen, onClose }) => {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!isOpen) return;

    const fetchProfile = async () => {
      setLoading(true);
      setError(null);
      try {
        const token = localStorage.getItem("auth_token");
        if (!token) {
          // Fallback to localStorage data
          setProfile({
            id: localStorage.getItem("auth_user_id") || "",
            email: localStorage.getItem("auth_email") || "",
            full_name: localStorage.getItem("auth_name") || "Người dùng",
            role: localStorage.getItem("auth_role") || "student",
            student_id: null,
            major_code: null,
            faculty: null,
            avatar_url: null,
            is_active: true,
          });
          setLoading(false);
          return;
        }

        const res = await fetch(`/api/v1/auth/me?token=${encodeURIComponent(token)}`);
        if (res.ok) {
          const data = await res.json();
          setProfile(data);
        } else {
          // Fallback to localStorage
          setProfile({
            id: localStorage.getItem("auth_user_id") || "",
            email: localStorage.getItem("auth_email") || "",
            full_name: localStorage.getItem("auth_name") || "Người dùng",
            role: localStorage.getItem("auth_role") || "student",
            student_id: null,
            major_code: null,
            faculty: null,
            avatar_url: null,
            is_active: true,
          });
        }
      } catch (err) {
        console.error("Failed to fetch profile:", err);
        // Fallback to localStorage
        setProfile({
          id: localStorage.getItem("auth_user_id") || "",
          email: localStorage.getItem("auth_email") || "",
          full_name: localStorage.getItem("auth_name") || "Người dùng",
          role: localStorage.getItem("auth_role") || "student",
          student_id: null,
          major_code: null,
          faculty: null,
          avatar_url: null,
          is_active: true,
        });
      } finally {
        setLoading(false);
      }
    };

    fetchProfile();
  }, [isOpen]);

  if (!isOpen) return null;

  const getRoleColor = (role: string) => {
    switch (role) {
      case "admin": return "from-red-500 to-orange-500";
      case "staff": return "from-purple-500 to-indigo-500";
      default: return "from-cyan-500 to-blue-500";
    }
  };

  const getInitials = (name: string) => {
    return name
      .split(" ")
      .map((w) => w[0])
      .slice(-2)
      .join("")
      .toUpperCase();
  };

  return (
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center"
      onClick={onClose}
    >
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm animate-fade-in" />

      {/* Modal */}
      <div
        className="relative w-[420px] max-w-[92vw] max-h-[90vh] overflow-y-auto rounded-2xl shadow-2xl animate-modal-in"
        onClick={(e) => e.stopPropagation()}
        style={{
          background: "linear-gradient(145deg, rgba(255,255,255,0.97), rgba(241,245,249,0.97))",
        }}
      >
        {/* Close button */}
        <button
          onClick={onClose}
          className="absolute top-4 right-4 z-10 p-1.5 rounded-full bg-white/80 hover:bg-slate-100 text-slate-500 hover:text-slate-700 transition-all shadow-md"
          title="Đóng"
        >
          <span className="material-symbols-outlined text-[20px]">close</span>
        </button>

        {/* Header with gradient */}
        <div
          className={`relative h-28 rounded-t-2xl bg-gradient-to-br ${
            profile ? getRoleColor(profile.role) : "from-cyan-500 to-blue-500"
          }`}
        >
          <div className="absolute inset-0 opacity-20">
            <svg className="w-full h-full" viewBox="0 0 400 120" fill="none">
              <circle cx="360" cy="20" r="60" fill="white" opacity="0.15" />
              <circle cx="40" cy="100" r="40" fill="white" opacity="0.1" />
              <circle cx="200" cy="-10" r="80" fill="white" opacity="0.08" />
            </svg>
          </div>
        </div>

        {/* Avatar */}
        <div className="flex justify-center -mt-12 relative z-10">
          <div className="size-24 rounded-full border-4 border-white shadow-xl overflow-hidden bg-slate-200">
            {profile?.avatar_url ? (
              <img
                src={profile.avatar_url}
                alt="Avatar"
                className="size-full object-cover"
              />
            ) : (
              <div className={`size-full flex items-center justify-center bg-gradient-to-br ${
                profile ? getRoleColor(profile.role) : "from-cyan-500 to-blue-500"
              } text-white text-2xl font-bold`}>
                {profile ? getInitials(profile.full_name) : "?"}
              </div>
            )}
          </div>
        </div>

        {/* Content */}
        <div className="px-6 pb-6 pt-3">
          {loading ? (
            <div className="flex flex-col items-center py-8 gap-3">
              <div className="size-8 border-3 border-cyan-500 border-t-transparent rounded-full animate-spin" />
              <p className="text-sm text-slate-400">Đang tải thông tin...</p>
            </div>
          ) : profile ? (
            <>
              {/* Name & Role */}
              <div className="text-center mb-5">
                <h3 className="text-xl font-bold text-slate-900 mb-1">
                  {profile.full_name}
                </h3>
                <span
                  className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-semibold text-white bg-gradient-to-r ${getRoleColor(profile.role)}`}
                >
                  <span className="material-symbols-outlined text-[14px]">
                    {profile.role === "admin" ? "shield" : profile.role === "staff" ? "badge" : "school"}
                  </span>
                  {ROLE_LABELS[profile.role] || profile.role}
                </span>
              </div>

              {/* Info Grid */}
              <div className="space-y-2.5">
                {profile.student_id && (
                  <InfoRow icon="badge" label="Mã sinh viên" value={profile.student_id} />
                )}
                <InfoRow icon="mail" label="Email" value={profile.email} />
                {profile.phone && (
                  <InfoRow icon="phone" label="Số điện thoại" value={profile.phone} />
                )}
                {profile.faculty && (
                  <InfoRow icon="apartment" label="Khoa" value={profile.faculty} />
                )}
                {profile.major_code && (
                  <InfoRow
                    icon="menu_book"
                    label="Ngành"
                    value={MAJOR_LABELS[profile.major_code] || profile.major_code}
                  />
                )}
                {profile.year && (
                  <InfoRow icon="calendar_month" label="Năm" value={`Năm ${profile.year}`} />
                )}
                <InfoRow
                  icon={profile.is_active ? "check_circle" : "cancel"}
                  label="Trạng thái"
                  value={profile.is_active ? "Đang hoạt động" : "Đã khóa"}
                  valueColor={profile.is_active ? "text-green-600" : "text-red-500"}
                />
              </div>

              {/* Account ID (muted) */}
              <div className="mt-5 pt-4 border-t border-slate-100">
                <p className="text-[10px] text-slate-400 text-center font-mono tracking-wider">
                  ID: {profile.id}
                </p>
              </div>
            </>
          ) : (
            <div className="text-center py-8">
              <span className="material-symbols-outlined text-4xl text-red-400 mb-2">error</span>
              <p className="text-sm text-slate-500">Không thể tải thông tin người dùng</p>
            </div>
          )}
        </div>
      </div>

      {/* Inline styles for animations */}
      <style>{`
        @keyframes fade-in {
          from { opacity: 0; }
          to { opacity: 1; }
        }
        @keyframes modal-in {
          from { opacity: 0; transform: scale(0.92) translateY(16px); }
          to { opacity: 1; transform: scale(1) translateY(0); }
        }
        .animate-fade-in {
          animation: fade-in 0.2s ease-out;
        }
        .animate-modal-in {
          animation: modal-in 0.3s cubic-bezier(0.16, 1, 0.3, 1);
        }
      `}</style>
    </div>
  );
};

// Helper Row Component
const InfoRow: React.FC<{
  icon: string;
  label: string;
  value: string;
  valueColor?: string;
}> = ({ icon, label, value, valueColor = "text-slate-800" }) => (
  <div className="flex items-center gap-3 p-3 rounded-xl bg-slate-50/80 hover:bg-slate-100/80 transition-colors group">
    <div className="size-9 rounded-lg bg-white shadow-sm flex items-center justify-center shrink-0 group-hover:shadow-md transition-shadow">
      <span className="material-symbols-outlined text-[18px] text-slate-500">{icon}</span>
    </div>
    <div className="flex-1 min-w-0">
      <p className="text-[10px] uppercase tracking-wider text-slate-400 font-semibold mb-0.5">{label}</p>
      <p className={`text-sm font-medium truncate ${valueColor}`} title={value}>{value}</p>
    </div>
  </div>
);

export default UserProfileModal;
