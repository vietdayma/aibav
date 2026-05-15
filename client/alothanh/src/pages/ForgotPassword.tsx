import React, { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useGoogleLogin } from "@react-oauth/google";
import logohvnh from "../assets/logohvnh.png";

// ── HVNH Student email regex: 25a4041918@hvnh.edu.vn ─────────────────────────
const HVNH_PATTERN = /^[0-9]{2}[a-zA-Z][0-9]{7}@hvnh\.edu\.vn$/i;

// ── Google's official 4-color G logo ─────────────────────────────────────────
const GoogleIcon: React.FC<{ size?: number }> = ({ size = 22 }) => (
  <svg width={size} height={size} viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg">
    <path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z" />
    <path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z" />
    <path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z" />
    <path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z" />
  </svg>
);

type Step = "input" | "google_verify";

const ForgotPassword: React.FC = () => {
  const navigate = useNavigate();
  const [step, setStep] = useState<Step>("input");
  const [email, setEmail] = useState("");
  const [emailError, setEmailError] = useState("");
  const [verifiedEmail, setVerifiedEmail] = useState("");
  const [googleError, setGoogleError] = useState("");
  const [googleLoading, setGoogleLoading] = useState(false);

  // ── Step 1: Validate email format ─────────────────────────────────────────
  const handleEmailSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = email.trim().toLowerCase();
    setEmailError("");

    if (!trimmed) {
      setEmailError("Vui lòng nhập địa chỉ email.");
      return;
    }
    if (!HVNH_PATTERN.test(trimmed)) {
      setEmailError("Email phải đúng định dạng mã sinh viên HVNH. Ví dụ: 25aXXXXXXX@hvnh.edu.vn");
      return;
    }
    setVerifiedEmail(trimmed);
    setStep("google_verify");
  };

  // ── Step 2: Real Google OAuth — opens Google account picker popup ──────────
  const googleLogin = useGoogleLogin({
    // flow: "implicit" → trả về access_token ngay, không cần server exchange
    flow: "implicit",

    // Hạn chế chỉ nhận tài khoản @hvnh.edu.vn (Google Workspace hosted domain)
    // nếu trường dùng Google Workspace. Nếu không, bỏ comment hd.
    // hosted_domain: "hvnh.edu.vn",

    scope: "email profile",

    onSuccess: (tokenResponse) => {
      setGoogleLoading(true);
      setGoogleError("");

      // Lấy thông tin user từ Google userinfo API
      fetch("https://www.googleapis.com/oauth2/v3/userinfo", {
        headers: { Authorization: `Bearer ${tokenResponse.access_token}` },
      })
        .then((res) => res.json())
        .then((userInfo) => {
          const googleEmail: string = (userInfo.email || "").toLowerCase();

          // Kiểm tra email Google phải khớp với email đã nhập
          if (googleEmail !== verifiedEmail) {
            setGoogleError(
              `Tài khoản Google (${googleEmail}) không khớp với email sinh viên (${verifiedEmail}). Vui lòng đăng nhập đúng tài khoản.`
            );
            setGoogleLoading(false);
            return;
          }

          // Kiểm tra email phải là @hvnh.edu.vn
          if (!googleEmail.endsWith("@hvnh.edu.vn")) {
            setGoogleError(
              "Chỉ chấp nhận tài khoản Google có đuôi @hvnh.edu.vn. Vui lòng dùng email sinh viên HVNH."
            );
            setGoogleLoading(false);
            return;
          }

          // ✅ Xác minh thành công → chuyển sang trang đặt mật khẩu mới
          navigate("/reset-password", {
            state: { email: verifiedEmail, google_verified: true },
          });
        })
        .catch(() => {
          setGoogleError("Không thể lấy thông tin tài khoản Google. Vui lòng thử lại.");
          setGoogleLoading(false);
        });
    },

    onError: (error) => {
      console.error("Google OAuth error:", error);
      setGoogleError("Đăng nhập Google thất bại. Vui lòng thử lại.");
    },
  });

  // ── Trigger Google popup ──────────────────────────────────────────────────
  const handleGoogleClick = () => {
    setGoogleError("");
    googleLogin();
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-[#0f172a] via-[#1e293b] to-[#0ea5e9] relative overflow-hidden">
      {/* Background blobs */}
      <div className="absolute top-[-120px] left-[-120px] w-[400px] h-[400px] bg-cyan-500/20 rounded-full blur-3xl animate-pulse" />
      <div className="absolute bottom-[-100px] right-[-100px] w-[350px] h-[350px] bg-blue-600/20 rounded-full blur-3xl animate-pulse" />
      <div className="absolute top-[40%] left-[60%] w-[200px] h-[200px] bg-purple-500/10 rounded-full blur-2xl" />

      <div className="relative z-10 w-full max-w-md mx-4">
        <div className="backdrop-blur-xl bg-white/10 border border-white/20 rounded-3xl shadow-2xl p-8 md:p-10">

          {/* Logo & Title */}
          <div className="text-center mb-8">
            <img src={logohvnh} alt="HVNH Logo" className="w-16 h-16 object-contain mb-4 mx-auto" />
            <h1 className="text-2xl font-bold text-white tracking-tight">Quên mật khẩu</h1>
            <p className="text-slate-300 text-sm mt-1">
              {step === "input"
                ? "Nhập email sinh viên để tiếp tục"
                : "Xác minh danh tính qua Google"}
            </p>
          </div>

          {/* ═══ STEP 1: Email Input ═══ */}
          {step === "input" && (
            <form onSubmit={handleEmailSubmit} className="space-y-5">
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1.5">
                  Email sinh viên HVNH
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 flex items-center pl-3.5 text-slate-400">
                    <svg xmlns="http://www.w3.org/2000/svg" className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M16 12a4 4 0 10-8 0 4 4 0 008 0zm0 0v1.5a2.5 2.5 0 005 0V12a9 9 0 10-9 9m4.5-1.206a8.959 8.959 0 01-4.5 1.207" />
                    </svg>
                  </span>
                  <input
                    type="text"
                    value={email}
                    onChange={(e) => { setEmail(e.target.value); setEmailError(""); }}
                    className="w-full pl-11 pr-4 py-3 bg-white/10 border border-white/20 rounded-xl text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-cyan-400/60 focus:border-transparent transition-all duration-200"
                    placeholder="25a4041918@hvnh.edu.vn"
                    autoFocus
                  />
                </div>
                {emailError && (
                  <p className="mt-2 text-xs text-red-300 flex items-center gap-1.5">
                    <svg className="w-4 h-4 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                      <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
                    </svg>
                    {emailError}
                  </p>
                )}
              </div>

              {/* Hint box */}
              <div className="rounded-xl bg-white/5 border border-white/10 px-4 py-3 text-xs text-slate-300 leading-relaxed space-y-0.5">
                <p><span className="font-semibold text-cyan-300">📌 Định dạng email:</span></p>
                <p>Mã sinh viên + <code className="text-yellow-300">@hvnh.edu.vn</code></p>
                <p>Ví dụ: <code className="text-yellow-300">25a4041918@hvnh.edu.vn</code></p>
              </div>

              <button
                type="submit"
                className="w-full py-3 rounded-xl font-semibold text-white bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 shadow-lg shadow-cyan-500/25 transition-all duration-300"
              >
                Tiếp tục →
              </button>
            </form>
          )}

          {/* ═══ STEP 2: Google Verification ═══ */}
          {step === "google_verify" && (
            <div className="space-y-5">
              {/* Email badge */}
              <div className="flex items-center gap-3 bg-white/5 border border-white/10 rounded-xl px-4 py-3">
                <div className="w-8 h-8 rounded-full bg-cyan-500/20 flex items-center justify-center flex-shrink-0">
                  <svg className="w-4 h-4 text-cyan-300" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M16 12a4 4 0 10-8 0 4 4 0 008 0zm0 0v1.5a2.5 2.5 0 005 0V12a9 9 0 10-9 9m4.5-1.206a8.959 8.959 0 01-4.5 1.207" />
                  </svg>
                </div>
                <div className="min-w-0 flex-1">
                  <p className="text-xs text-slate-400">Đặt lại mật khẩu cho</p>
                  <p className="text-sm font-semibold text-white truncate">{verifiedEmail}</p>
                </div>
                <button
                  onClick={() => { setStep("input"); setGoogleError(""); }}
                  className="text-xs text-slate-400 hover:text-white transition-colors flex-shrink-0"
                >
                  Đổi
                </button>
              </div>

              {/* Instruction */}
              <div className="rounded-xl bg-blue-500/10 border border-blue-400/20 px-4 py-3 text-xs text-blue-200 leading-relaxed space-y-1">
                <p className="font-semibold">🔐 Yêu cầu xác minh:</p>
                <p>
                  Đăng nhập vào tài khoản Google <span className="font-semibold text-white">{verifiedEmail}</span>.
                  Hệ thống chỉ chấp nhận đúng email sinh viên HVNH đã nhập ở bước trước.
                </p>
              </div>

              {/* Error */}
              {googleError && (
                <div className="flex items-start gap-2 bg-red-500/20 border border-red-400/30 text-red-200 rounded-xl px-4 py-3 text-sm">
                  <svg className="w-5 h-5 mt-0.5 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  <span>{googleError}</span>
                </div>
              )}

              {/* ── Real Google OAuth Button ── */}
              <button
                id="google-oauth-btn"
                onClick={handleGoogleClick}
                disabled={googleLoading}
                className="w-full flex items-center justify-center gap-3 bg-white hover:bg-gray-50 active:bg-gray-100 text-gray-700 font-semibold py-3 px-5 rounded-xl transition-all duration-200 disabled:opacity-60 disabled:cursor-not-allowed"
                style={{ boxShadow: "0 2px 14px rgba(0,0,0,0.3)" }}
              >
                {googleLoading ? (
                  <>
                    <svg className="animate-spin h-5 w-5 text-gray-500" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                    </svg>
                    <span className="text-gray-600">Đang xác minh...</span>
                  </>
                ) : (
                  <>
                    <GoogleIcon size={22} />
                    <span>Tiếp tục với Google</span>
                  </>
                )}
              </button>

              <p className="text-center text-xs text-slate-400 leading-relaxed">
                Trình duyệt sẽ mở cửa sổ chọn tài khoản Google.{" "}
                <span className="text-cyan-300">Chỉ chấp nhận @hvnh.edu.vn</span>
              </p>
            </div>
          )}

          {/* Back to login */}
          <div className="mt-6 flex items-center justify-center gap-1 text-sm text-slate-400">
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
            </svg>
            <Link to="/login" className="text-cyan-400 hover:text-cyan-300 transition-colors font-medium">
              Quay lại đăng nhập
            </Link>
          </div>

          <p className="text-center text-xs text-slate-500 mt-4">
            © 2026 HVNH · Học viện Ngân hàng
          </p>
        </div>
      </div>
    </div>
  );
};

export default ForgotPassword;
