@echo off
setlocal
title Reviewlab Launcher
cd /d "%~dp0"
if not exist "backend\.venv\Scripts\python.exe" goto setup
if not exist "frontend\node_modules\vite\bin\vite.js" goto setup
where node.exe >nul 2>&1 || goto setup

set "AI_PROVIDER=disabled"
curl.exe -fsS --max-time 2 http://127.0.0.1:8001/docs >nul 2>&1
if errorlevel 1 start "Reviewlab Backend" /min "%CD%\backend\.venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --http h11 --loop asyncio
curl.exe -fsS --max-time 2 http://localhost:5174/ >nul 2>&1
if errorlevel 1 start "Reviewlab Frontend" /min /d "%CD%\frontend" node.exe node_modules/vite/bin/vite.js
echo Starting Reviewlab...
powershell.exe -NoProfile -Command "for ($i=0; $i -lt 20; $i++) { try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 'http://127.0.0.1:8001/docs' | Out-Null; Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 'http://localhost:5174/' | Out-Null; exit 0 } catch { Start-Sleep -Seconds 1 } }; exit 1"
if errorlevel 1 (
    echo Reviewlab did not start. Check the backend and frontend windows for errors.
    pause
    exit /b 1
)
echo Reviewlab is ready: http://localhost:5174/
start "" "http://localhost:5174/"
echo You can close this launcher window. Keep the server windows open.
pause
exit /b 0

:setup
echo Complete the one-time Windows setup in README.md, then double-click this file again.
pause
exit /b 1
