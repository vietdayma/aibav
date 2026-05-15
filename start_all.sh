#!/bin/bash
# =========================================================================
# Script chạy toàn bộ dự án BAV Hệ thống AI (Dành cho Git Bash / WSL / Mac)
# =========================================================================

echo "🚀 Bắt đầu khởi chạy bộ hệ thống BAV Global Multi-Agent..."

# Lấy đường dẫn gốc hiện tại (nơi đặt file .sh)
BASE_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
export PYTHONPATH="$BASE_DIR"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONIOENCODING="utf-8"
export PYTHONUTF8=1

# 1. Chạy Backend (FastAPI)
echo "➤ [1/4] Đang khởi động FastAPI Backend (Port 8000)..."
"$BASE_DIR/.venv/Scripts/python" "$BASE_DIR/server/main.py" &
BACKEND_PID=$!

# 2. Chạy Frontend (React)
echo "➤ [2/4] Đang khởi động React Frontend..."
cd "$BASE_DIR/client/alothanh"
npm start &
FRONTEND_PID=$!

# 3. Chạy Streamlit
echo "➤ [3/4] Đang khởi động Streamlit Dashboard..."
cd "$BASE_DIR"
"$BASE_DIR/.venv/Scripts/streamlit" run "$BASE_DIR/dashboard/app.py" --server.runOnSave true &
STREAM_PID=$!

# 4. Chạy Ngrok
echo "➤ [4/4] Đang khởi động Ngrok tại Port 8000..."
ngrok http 8000 &
NGROK_PID=$!

echo "=================================================="
echo "✅ Tất cả services đã được khởi động!"
echo "👉 NHẤN CTRL+C ĐỂ TẮT TOÀN BỘ DỊCH VỤ"
echo "=================================================="

# Hàm dọn dẹp khi người dùng bấm Ctrl+C
cleanup() {
    echo ""
    echo "🛑 Đang tắt toàn bộ hệ thống..."
    kill $BACKEND_PID
    kill $FRONTEND_PID
    kill $STREAM_PID
    kill $NGROK_PID
    echo "✅ Đã dọn dẹp và tắt xong!"
    exit 0
}

# Đăng ký sự kiện tắt
trap cleanup SIGINT SIGTERM

# Chờ các tiến trình con
wait
