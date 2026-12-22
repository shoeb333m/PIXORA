@echo off
setlocal
cd /d "%~dp0"
if not exist backend\.venv\Scripts\python.exe (
  echo Please run setup_windows.bat first.
  pause
  exit /b 1
)
if not exist frontend\node_modules (
  echo Please run setup_windows.bat first.
  pause
  exit /b 1
)
start "PIXORA Backend" /D "%~dp0backend" cmd /k ".venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
start "PIXORA Website" /D "%~dp0frontend" cmd /k "npm run dev"
timeout /t 3 /nobreak >nul
start http://localhost:5173
