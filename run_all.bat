@echo off
title AI Interview Coach Launcher
echo ==================================================
echo       Starting AI Interview Coach Platform        
echo ==================================================
echo.

:: Get the directory where this script is located
set "PROJECT_DIR=%~dp0"

echo [1/2] Starting Backend (FastAPI on Port 8001)...
start "AI Interview Coach - Backend" cmd /k "cd /d %PROJECT_DIR%backend && .\venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload"

timeout /t 3 /nobreak >nul

echo [2/2] Starting Frontend (React Vite on Port 5173)...
start "AI Interview Coach - Frontend" cmd /k "cd /d %PROJECT_DIR%frontend && npm run dev"

echo.
echo ==================================================
echo Both servers are launching!
echo - Backend API & Docs: http://127.0.0.1:8001/docs
echo - Frontend Web App:  http://localhost:5173
echo ==================================================
pause
