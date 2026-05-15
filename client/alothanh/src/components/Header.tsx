import React from "react";
import { useNavigate } from "react-router-dom";
import logohvnh from "../assets/logohvnh.png";

const Header: React.FC = () => {
  const navigate = useNavigate();
  const email = localStorage.getItem("auth_email") || "";

  const handleLogout = () => {
    localStorage.removeItem("auth_role");
    localStorage.removeItem("auth_email");
    navigate("/login");
  };

  return (
    <header className="h-16 min-h-[64px] shrink-0 sticky top-0 flex items-center justify-between px-4 sm:px-8 bg-white/80 dark:bg-slate-900/80 backdrop-blur-md border-b border-slate-200 dark:border-slate-800 z-20 gap-3">
      {/* Left: Logo + Title */}
      <div className="flex items-center gap-3 min-w-0 flex-1">
        <img
          src={logohvnh}
          alt="HVNH Logo"
          className="w-8 h-8 object-contain shrink-0"
        />
        <h2 className="font-bold text-slate-800 dark:text-white text-sm sm:text-base leading-tight truncate hidden sm:block">
          Hệ thống hỗ trợ người học BAV
        </h2>
      </div>

      {/* Right: Email + Logout */}
      <div className="flex items-center gap-2 sm:gap-3 shrink-0">
        {email && (
          <span
            className="text-sm text-slate-500 dark:text-slate-400 hidden md:inline-block max-w-[200px] truncate"
            title={email}
          >
            {email}
          </span>
        )}
        <button
          onClick={handleLogout}
          className="px-3 sm:px-4 py-2 text-sm font-bold text-white bg-red-500 rounded-lg hover:bg-red-600 active:scale-95 transition-all shadow-md shadow-red-500/20 whitespace-nowrap"
        >
          Đăng xuất
        </button>
      </div>
    </header>
  );
};

export default Header;