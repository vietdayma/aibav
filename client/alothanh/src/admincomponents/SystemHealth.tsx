import React, { useEffect, useState } from "react";

const UserManagement: React.FC = () => {
  //  user
  const [users, setUsers] = useState<any[]>([]);

  useEffect(() => {
    // dánhach user
    // fetch("/api/admin/users")
    //   .then(res => res.json())
    //   .then(data => setUsers(data));
  }, []);

  return (
    <div className="bg-white rounded-lg shadow p-4">
      <h2 className="font-semibold text-lg mb-2">Quản Lý Người Dùng</h2>
      <div className="mb-2">
        <div className="font-medium">Danh Sách User</div>
        <ul className="text-sm list-disc ml-5">
          <li>Tìm kiếm</li>
          <li>Bộ lọc</li>
          <li>Xuất dữ liệu</li>
        </ul>
        {/* bangusser oday */}
        {/* <UserTable users={users} /> */}
      </div>
      <div>
        <div className="font-medium">Chi Tiết User</div>
        <ul className="text-sm list-disc ml-5">
          <li>Hồ sơ (Profile)</li>
          <li>Hoạt động</li>
          <li>Lịch sử chat</li>
        </ul>
        {/* lam them hien thi chi tiet khi chon */}
      </div>
    </div>
  );
};

export default UserManagement;