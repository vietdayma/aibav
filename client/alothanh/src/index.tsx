import React, { useState, useEffect } from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { GoogleOAuthProvider } from "@react-oauth/google";

import Login from "./pages/Login";
import ForgotPassword from "./pages/ForgotPassword";
import ResetPassword from "./pages/ResetPassword";
import App from "./pages/App";
import AdminApp from "./pages/AdminApp";

import "./index.css";

const BASE_URL = (process.env.REACT_APP_API_URL || "http://localhost:8000") + "/api/v1";

// ── Auth guard helpers ────────────────────────────────────────────────────────
function getStoredToken(): string | null {
  return localStorage.getItem("auth_token");
}

function getStoredRole(): string | null {
  return localStorage.getItem("auth_role");
}

function clearAuth() {
  localStorage.removeItem("auth_token");
  localStorage.removeItem("auth_role");
  localStorage.removeItem("auth_email");
}

// ── Verify token with server (prevents forged localStorage values) ────────────
async function verifyAdminToken(): Promise<boolean> {
  const token = getStoredToken();
  if (!token) return false;
  try {
    const res = await fetch(`${BASE_URL}/auth/me`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) {
      clearAuth();
      return false;
    }
    const data = await res.json();
    // Double-check role from server response
    if (data.role !== "admin") {
      clearAuth();
      return false;
    }
    return true;
  } catch {
    return false;
  }
}

// ── RequireAuth: any authenticated user ──────────────────────────────────────
const RequireAuth: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const token = getStoredToken();
  const role  = getStoredRole();
  if (!token || !role) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

// ── RequireAdmin: server-verified admin role ──────────────────────────────────
const RequireAdmin: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  // Fast local check first (UX — avoid flash)
  const localRole = getStoredRole();
  const token     = getStoredToken();

  const [verified, setVerified]   = useState<boolean | null>(
    localRole === "admin" && !!token ? null : false  // null = "checking"
  );

  useEffect(() => {
    // Only run server verification if local state looks like admin
    if (localRole === "admin" && token) {
      verifyAdminToken().then(ok => setVerified(ok));
    } else {
      setVerified(false);
    }
  }, [localRole, token]);

  // While verifying — show a minimal loading screen (prevents content flash)
  if (verified === null) {
    return (
      <div
        style={{
          minHeight: "100vh",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          background: "#0f172a",
          flexDirection: "column",
          gap: 16,
        }}
      >
        <div
          style={{
            width: 40,
            height: 40,
            border: "3px solid #1e40af",
            borderTop: "3px solid #60a5fa",
            borderRadius: "50%",
            animation: "spin 0.8s linear infinite",
          }}
        />
        <style>{`@keyframes spin{to{transform:rotate(360deg)}}`}</style>
        <span style={{ color: "#94a3b8", fontSize: 14 }}>Đang xác thực quyền truy cập…</span>
      </div>
    );
  }

  if (!verified) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

const root = ReactDOM.createRoot(document.getElementById("root") as HTMLElement);

root.render(
  <React.StrictMode>
    <GoogleOAuthProvider clientId={process.env.REACT_APP_GOOGLE_CLIENT_ID!}>
      <BrowserRouter>
        <Routes>
          {/* Public routes */}
          <Route path="/login" element={<Login />} />
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/reset-password" element={<ResetPassword />} />

          {/* Protected: user */}
          <Route
            path="/chat"
            element={
              <RequireAuth>
                <App />
              </RequireAuth>
            }
          />

          {/* Protected: admin — server-verified */}
          <Route
            path="/admin/*"
            element={
              <RequireAdmin>
                <AdminApp />
              </RequireAdmin>
            }
          />

          {/* Default */}
          <Route path="/" element={<Navigate to="/login" replace />} />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </BrowserRouter>
    </GoogleOAuthProvider>
  </React.StrictMode>
);
