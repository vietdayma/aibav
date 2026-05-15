import React, { useRef } from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import {
  faMagnifyingGlass,
  faFileExport,
  faFilter,
} from "@fortawesome/free-solid-svg-icons";
import { UserFilters } from "../types/user";

interface Props {
  filters: UserFilters;
  onSearchChange: (val: string) => void;
  onFilterChange: (key: keyof UserFilters, val: any) => void;
  total: number;
}

const ROLE_TABS = [
  { key: "all", label: "Tất cả" },
  { key: "student", label: "Sinh viên" },
  { key: "admin", label: "Admin" },
];

const STATUS_OPTIONS = [
  { key: "all", label: "Hoạt động" },
  { key: "inactive", label: "Bị khóa" },
];

const UserFilter: React.FC<Props> = ({ filters, onSearchChange, onFilterChange, total }) => {
  const inputRef = useRef<HTMLInputElement>(null);

  return (
    <div
      className="bg-white rounded-2xl mb-4 overflow-hidden"
      style={{ border: "1px solid #e2e8f0", boxShadow: "0 1px 4px rgba(0,0,0,0.06)" }}
    >
      {/* ── Search bar ── */}
      <div className="px-5 pt-4 pb-3" style={{ borderBottom: "1px solid #f1f5f9" }}>
        <div className="flex items-center gap-3">
          {/* Search input */}
          <div className="relative flex-1">
            <FontAwesomeIcon
              icon={faMagnifyingGlass}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-sm"
            />
            <input
              ref={inputRef}
              type="text"
              placeholder="Tìm theo tên, email, mã SV..."
              className="w-full pl-9 pr-4 py-2.5 text-sm rounded-xl outline-none transition-all"
              style={{
                border: "1.5px solid #e2e8f0",
                background: "#f8fafc",
                color: "#334155",
                fontSize: "0.875rem",
              }}
              onChange={(e) => onSearchChange(e.target.value)}
              onFocus={(e) => (e.target.style.borderColor = "#0891b2")}
              onBlur={(e) => (e.target.style.borderColor = "#e2e8f0")}
            />
          </div>

          {/* Status filter */}
          <div className="flex items-center gap-1 rounded-xl p-1" style={{ background: "#f1f5f9" }}>
            {STATUS_OPTIONS.map((s) => {
              const isActive =
                s.key === "all" ? filters.is_active !== false : filters.is_active === false;
              return (
                <button
                  key={s.key}
                  className="px-3 py-1.5 rounded-lg text-xs font-semibold transition-all"
                  style={{
                    background: isActive ? "#0891b2" : "transparent",
                    color: isActive ? "#fff" : "#64748b",
                  }}
                  onClick={() =>
                    onFilterChange("is_active", s.key === "inactive" ? false : null)
                  }
                >
                  {s.label}
                </button>
              );
            })}
          </div>

        </div>
      </div>

      {/* ── Role tabs ── */}
      <div className="px-5 py-2 flex items-center justify-between">
        <div className="flex items-center gap-1">
          <FontAwesomeIcon icon={faFilter} className="text-slate-400 text-xs mr-2" />
          <span className="text-xs text-slate-500 mr-3">Vai trò:</span>
          {ROLE_TABS.map((tab) => {
            const isActive = filters.role === tab.key;
            return (
              <button
                key={tab.key}
                className="px-3 py-1 rounded-full text-xs font-semibold transition-all"
                style={{
                  background: isActive ? "#eff6ff" : "transparent",
                  color: isActive ? "#1d4ed8" : "#64748b",
                  border: isActive ? "1px solid #bfdbfe" : "1px solid transparent",
                }}
                onClick={() => onFilterChange("role", tab.key)}
              >
                {tab.label}
              </button>
            );
          })}
        </div>
        <span className="text-xs text-slate-400">
          Hiển thị 1–{Math.min(20, total)} trong tổng số <strong>{total.toLocaleString("vi-VN")}</strong> bản ghi
        </span>
      </div>
    </div>
  );
};

export default UserFilter;
