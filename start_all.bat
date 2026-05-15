@echo off
chcp 65001 >nul
title BAV Global Multi-Agent Manager

set "BASE_DIR=D:\Graduation_Thesis"
set "PYTHON=%BASE_DIR%\.venv\Scripts\python.exe"
set "FE_DIR=%BASE_DIR%\client\alothanh"
set "NGROK=%BASE_DIR%\ngrok-bin\ngrok.exe"

set "PYTHONPATH=%BASE_DIR%"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"

echo Bat dau khoi chay BAV Global Multi-Agent Services...
echo ==========================================================

rem ---- Clear Python cache ---------------------------------------------------
echo [0/3] Xoa cache cu...
for /d /r "%BASE_DIR%\server" %%d in (__pycache__) do (
    if exist "%%d" rd /s /q "%%d" 2>nul
)
del /s /q "%BASE_DIR%\server\*.pyc" 2>nul
if exist "%FE_DIR%\node_modules\.cache" rd /s /q "%FE_DIR%\node_modules\.cache" 2>nul
echo    Cache da duoc xoa thanh cong!
echo.

rem ---- 1. Backend FastAPI ---------------------------------------------------
echo [1/3] Khoi dong Backend Server (FastAPI)...
start "BAV Server (FastAPI)" cmd /k "set PYTHONPATH=%BASE_DIR% && set PYTHONIOENCODING=utf-8 && cd /d %BASE_DIR% && %PYTHON% server\main.py"

rem ---- 2. Frontend React ---------------------------------------------------
echo [2/3] Khoi dong Frontend (React)...
start "BAV Frontend (React)" cmd /k "cd /d %FE_DIR% && set BROWSER=none && npm start"

rem ---- 3. Ngrok ------------------------------------------------------------
echo [3/3] Khoi dong Ngrok (Port 8000)...
start "Ngrok Port 8000" cmd /k "%NGROK% http 8000 --region=ap"

echo ==========================================================
echo BAV SYSTEM STARTED SUCCESSFULLY!
echo Tat ca cac service da duoc mo trong cac cua so Terminal rieng biet.
echo.
echo Chi tiet cac cong dang chay:
echo   - Backend API:    http://localhost:8000
echo   - Giao dien (FE): http://localhost:5173 (hoac 3000)
echo   - Ngrok:          Dang forward port 8000
echo.
echo Ghi chu: De tat server, ban chi can dong cac cua so Terminal vua duoc mo len.
echo ==========================================================
pause
