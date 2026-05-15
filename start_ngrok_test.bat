@echo off
chcp 65001 >nul
title BAV Local Test — Ngrok Mode

set "BASE_DIR=D:\Graduation_Thesis"
set "PYTHON=%BASE_DIR%\.venv\Scripts\python.exe"
set "NGROK=%BASE_DIR%\ngrok-bin\ngrok.exe"
set "ENV_FILE=%BASE_DIR%\.env.local"

set "PYTHONPATH=%BASE_DIR%"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"

echo.
echo ============================================================
echo  BAV LOCAL TEST MODE — Backend + Ngrok
echo  n8n van dung online: https://scraping.n8nbav.space
echo  Backend: LOCAL (port 8000) qua Ngrok
echo ============================================================
echo.

rem ---- Clear Python cache ---------------------------------------------------
echo [0] Xoa Python cache cu...
for /d /r "%BASE_DIR%\server" %%d in (__pycache__) do (
    if exist "%%d" rd /s /q "%%d" 2>nul
)
del /s /q "%BASE_DIR%\server\*.pyc" 2>nul
echo     Done.
echo.

rem ---- 1. Backend FastAPI (dung .env.local) ----------------------------------
echo [1] Khoi dong Backend FastAPI (port 8000) voi .env.local...
start "BAV Backend [LOCAL]" cmd /k "title BAV Backend [LOCAL] && set PYTHONPATH=%BASE_DIR% && set PYTHONIOENCODING=utf-8 && cd /d %BASE_DIR% && copy /y .env.local .env.ngrok_test && set ENV_FILE=.env.ngrok_test && %PYTHON% server\main.py"

rem Doi backend khoi dong (5 giay)
echo     Dang cho backend khoi dong (5s)...
timeout /t 5 /nobreak >nul

rem ---- 2. Ngrok forward port 8000 -------------------------------------------
echo [2] Khoi dong Ngrok tunnel (port 8000)...
echo     Sau khi Ngrok hien thi URL -> copy URL do vao n8n clone workflow!
echo.
start "BAV Ngrok Tunnel" cmd /k "title Ngrok Tunnel && %NGROK% http 8000 --region=ap --log=stdout"

rem Doi ngrok lay URL (3 giay)
timeout /t 3 /nobreak >nul

rem ---- 3. Mo Ngrok Inspector --------------------------------------------------
echo [3] Mo Ngrok Inspector de xem request/response...
start "" "http://localhost:4040"

echo.
echo ============================================================
echo  CAC BUOC TIEP THEO:
echo.
echo  1. Xem URL Ngrok trong cua so "Ngrok Tunnel" 
echo     Vi du: https://xxxx-xxx-xxx.ngrok-free.app
echo.
echo  2. Vao n8n: https://scraping.n8nbav.space
echo     - Mo workflow production hien tai
echo     - Duplicate workflow (nhan phai -> Duplicate)
echo     - Trong workflow clone, doi moi node HTTP Request:
echo       URL cu:  https://bavassistant.io.vn/api/v1/...
echo       URL moi: https://xxxx-xxx-xxx.ngrok-free.app/api/v1/...
echo     - Giu nguyen X-API-Key: BAV_Secret_2026_###
echo.
echo  3. Test workflow clone trong n8n
echo     - Trigger thu cong (Execute Workflow)
echo     - Kiem tra log tai: http://localhost:4040
echo     - Kiem tra response tai: http://localhost:8000/docs
echo.
echo  4. Sau khi test xong -> tat ngrok -> n8n tu dong quay ve production
echo ============================================================
echo.
pause
