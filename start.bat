@echo off
setlocal enabledelayedexpansion
title Novel Harness

echo ========================================
echo   网络小说 AI 创作平台 - Novel Harness
echo ========================================
echo.

set "ROOT=%~dp0"
set "ROOT=%ROOT:~0,-1%"

:: Check .env exists
if not exist "%ROOT%\.env" (
    echo [WARN] .env file not found, copying from .env.example...
    copy "%ROOT%\.env.example" "%ROOT%\.env" >nul
    echo [INFO] .env created. Edit it and set DEEPSEEK_API_KEY + MYSQL_PASSWORD.
    echo.
)

:: ── Kill port conflicts ──────────────────────────────────
echo [0/3] Clearing port conflicts...

:: Kill anything on port 8090
for /f "tokens=5" %%a in ('netstat -ano ^| find ":8090" ^| find "LISTENING"') do (
    echo   Killing PID %%a on port 8090...
    taskkill /F /PID %%a >nul 2>&1
)
:: Kill anything on port 3000
for /f "tokens=5" %%a in ('netstat -ano ^| find ":3000" ^| find "LISTENING"') do (
    echo   Killing PID %%a on port 3000...
    taskkill /F /PID %%a >nul 2>&1
)
echo   Ports clear.
echo.

:: ── Start local MySQL service ────────────────────────────
echo [1/3] Starting MySQL service...
sc query MySQL80 2>nul | find "RUNNING" >nul
if errorlevel 1 (
    sc start MySQL80 >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] MySQL80 service not found. Is MySQL 8.0 installed?
        pause
        exit /b 1
    )
    :wait_mysql
    timeout /t 3 /nobreak >nul
    mysqladmin ping -u root --silent 2>nul
    if errorlevel 1 goto wait_mysql
    echo [OK] MySQL started.
) else (
    echo [OK] MySQL already running.
)

:: ── Create database and tables ───────────────────────────
echo [2/3] Setting up database...
mysql -u root -p123 -e "CREATE DATABASE IF NOT EXISTS novel_harness CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;" 2>nul

pushd "%ROOT%\backend"
python -c "from app.database import engine, Base; from app.models import *; Base.metadata.create_all(bind=engine); print('Tables OK')" 2>nul
if errorlevel 1 (
    echo [ERROR] Failed to create tables. Check MYSQL_PASSWORD in .env.
    popd
    pause
    exit /b 1
)
popd
echo [OK] Database ready.

:: ── Install backend deps if needed ───────────────────────
pip show fastapi >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing backend dependencies...
    pip install -r "%ROOT%\backend\requirements.txt" -q
)

:: ── Install frontend deps if needed ──────────────────────
if not exist "%ROOT%\frontend\node_modules" (
    echo [INFO] Installing frontend dependencies...
    pushd "%ROOT%\frontend"
    call npm install
    popd
)

:: ── Start services ──────────────────────────────────────
echo [3/3] Starting services...
echo.
echo   Backend  → http://localhost:8090
echo   API Docs → http://localhost:8090/docs
echo   Frontend → http://localhost:3000
echo.

start "Novel-Backend" /d "%ROOT%\backend" cmd /k "uvicorn app.main:app --reload --port 8090"
start "Novel-Frontend" /d "%ROOT%\frontend" cmd /k "npm run dev"

timeout /t 5 /nobreak >nul
start http://localhost:3000

echo ========================================
echo   All services started!
echo ========================================
echo.
pause
