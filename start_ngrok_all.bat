@echo off
chcp 65001 >nul
title BAV Local Test — Ngrok All

set "BASE_DIR=D:\Graduation_Thesis"
set "PYTHON=%BASE_DIR%\.venv\Scripts\python.exe"
set "NGROK=%BASE_DIR%\ngrok-bin\ngrok.exe"

set "PYTHONPATH=%BASE_DIR%"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONIOENCODING=utf-8"

echo ============================================================
echo Khoi dong Backend (Port 8000)
echo ============================================================
start "BAV Backend" cmd /k "cd /d %BASE_DIR% && %PYTHON% server\main.py"

echo Dang cho backend khoi dong...
timeout /t 5 /nobreak >nul

echo ============================================================
echo Khoi dong Frontend (Port 3000)
echo ============================================================
start "BAV Frontend" cmd /k "cd /d %BASE_DIR%\client\alothanh && npm start"

echo Dang cho frontend khoi dong...
timeout /t 5 /nobreak >nul

echo ============================================================
echo Khoi dong Ngrok cho Backend (8000) va Frontend (3000)
echo ============================================================
start "BAV Ngrok Tunnels" cmd /k "%NGROK% start --config=%BASE_DIR%\ngrok-multi.yml --config=%%USERPROFILE%%\.ngrok2\ngrok.yml --config=%%USERPROFILE%%\AppData\Local\ngrok\ngrok.yml --all"

timeout /t 3 /nobreak >nul
start "" "http://localhost:4040"

echo ============================================================
echo DONE!
echo Hay kiem tra Ngrok Dashboard tai: http://localhost:4040
echo ============================================================
pause
