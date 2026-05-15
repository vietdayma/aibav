import React from "react";

const AdminLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <div className="min-h-screen flex flex-col bg-gray-50">
    {/* Header */}
    <header className="h-14 bg-cyan-100 flex items-center px-6 shadow">
      <h1 className="text-xl font-bold">BẢNG QUẢN TRỊ (ADMIN DASHBOARD)</h1>
    </header>
    <div className="flex flex-1">
      {/* Sidebar */}
      <aside className="w-64 bg-white border-r border-slate-200 p-4">
        <nav>
          <ul className="space-y-2">
            <li><a href="#" className="font-medium hover:text-primary">Trang tổng quan</a></li>
            <li><a href="#" className="font-medium hover:text-primary">Quản lý người dùng</a></li>
            <li><a href="#" className="font-medium hover:text-primary">Kiểm soát chất lượng</a></li>
            <li><a href="#" className="font-medium hover:text-primary">Sức khỏe hệ thống</a></li>
          </ul>
        </nav>
      </aside>
      {/* Main content */}
      <main className="flex-1 p-8">{children}</main>
    </div>
  </div>
);

export default AdminLayout;