import React from "react";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faTriangleExclamation, faTrash, faXmark } from "@fortawesome/free-solid-svg-icons";
import { User } from "../types/user";

interface Props {
  user: User;
  onConfirm: () => void;
  onCancel: () => void;
}

const getInitials = (name: string) =>
  name.split(" ").map((w) => w[0]).slice(-2).join("").toUpperCase();

const DeleteConfirmModal: React.FC<Props> = ({ user, onConfirm, onCancel }) => (
  <>
    {/* Overlay */}
    <div
      className="fixed inset-0 z-50"
      style={{ background: "rgba(15,23,42,0.55)", backdropFilter: "blur(3px)" }}
      onClick={onCancel}
    />

    {/* Modal */}
    <div
      className="fixed z-50 bg-white rounded-2xl shadow-2xl overflow-hidden"
      style={{
        top: "50%", left: "50%",
        transform: "translate(-50%,-50%)",
        width: 420,
        animation: "fadeScaleIn 0.2s ease-out",
      }}
    >
      {/* Header */}
      <div className="px-6 pt-6 pb-4 flex items-start justify-between">
        <div className="flex items-center gap-3">
          <div
            className="w-12 h-12 rounded-full flex items-center justify-center"
            style={{ background: "#fef2f2" }}
          >
            <FontAwesomeIcon
              icon={faTriangleExclamation}
              className="text-lg"
              style={{ color: "#dc2626" }}
            />
          </div>
          <div>
            <h3 className="font-bold text-slate-800">Xác nhận xóa tài khoản</h3>
            <p className="text-xs text-slate-400 mt-0.5">Hành động này không thể hoàn tác</p>
          </div>
        </div>
        <button
          onClick={onCancel}
          className="text-slate-400 hover:text-slate-600 transition-colors w-8 h-8 flex items-center justify-center rounded-lg hover:bg-slate-100"
        >
          <FontAwesomeIcon icon={faXmark} />
        </button>
      </div>

      {/* Body */}
      <div className="px-6 pb-6">
        {/* User preview card */}
        <div
          className="rounded-xl p-4 mb-5 flex items-center gap-3"
          style={{ background: "#fef2f2", border: "1px solid #fecaca" }}
        >
          <div
            className="w-10 h-10 rounded-full flex items-center justify-center text-white font-bold text-sm flex-shrink-0"
            style={{ background: "#dc2626" }}
          >
            {getInitials(user.full_name)}
          </div>
          <div>
            <div className="font-semibold text-slate-800 text-sm">{user.full_name}</div>
            <div className="text-xs text-slate-500">{user.email}</div>
            {user.student_id && (
              <div className="text-xs text-slate-400 font-mono">{user.student_id}</div>
            )}
          </div>
        </div>

        <p className="text-sm text-slate-600 mb-5">
          Bạn có chắc chắn muốn xóa tài khoản của{" "}
          <strong className="text-slate-800">{user.full_name}</strong>?{" "}
          Toàn bộ lịch sử chat và dữ liệu liên quan sẽ bị xóa vĩnh viễn.
        </p>

        <div className="flex gap-3">
          <button
            onClick={onConfirm}
            className="flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl text-white text-sm font-bold transition-all hover:opacity-90 active:scale-95"
            style={{ background: "#dc2626" }}
          >
            <FontAwesomeIcon icon={faTrash} />
            Xóa tài khoản
          </button>
          <button
            onClick={onCancel}
            className="px-5 py-2.5 rounded-xl text-sm font-semibold hover:bg-slate-100 transition-all"
            style={{ color: "#64748b", border: "1.5px solid #e2e8f0" }}
          >
            Hủy
          </button>
        </div>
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

export default DeleteConfirmModal;
