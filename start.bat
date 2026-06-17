@echo off
chcp 65001 >nul
title Novel Harness

echo ========================================
echo   网络小说 AI 创作平台 - Novel Harness
echo ========================================
echo.

:: Check .env exists
if not exist ".env" (
    echo [WARN] .env file not found, copying from .env.example...
    copy .env.example .env >nul
    echo [INFO] .env created. Edit it and set DEEPSEEK_API_KEY + MYSQL_PASSWORD.
    echo.
)

:: Start local MySQL service
echo [1/3] Starting MySQL service...
sc query MySQL80 | find "RUNNING" >nul
if errorlevel 1 (
    sc start MySQL80 >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] MySQL80 service not found. Is MySQL 8.0 installed?
        pause
        exit /b 1
    )
    :: Wait for MySQL to be ready
    :wait_mysql
    timeout /t 3 /nobreak >nul
    mysqladmin ping -u root --silent 2>nul
    if errorlevel 1 goto wait_mysql
    echo [OK] MySQL started.
) else (
    echo [OK] MySQL already running.
)

:: Create database and tables
echo [2/3] Setting up database...
mysql -u root -p123 -e "CREATE DATABASE IF NOT EXISTS novel_harness CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;" 2>nul
cd /d "%~dp0backend"
python -c "from app.database import engine, Base; from app.models import *; Base.metadata.create_all(bind=engine); print('Tables OK')" 2>nul
if errorlevel 1 (
    echo [ERROR] Failed to create tables. Check MYSQL_PASSWORD in .env matches your MySQL root password.
    cd /d "%~dp0"
    pause
    exit /b 1
)
echo [OK] Database ready.

:: Install backend deps if needed
pip show fastapi >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing backend dependencies...
    pip install -r requirements.txt -q
)

:: Install frontend deps if needed
cd /d "%~dp0frontend"
if not exist "node_modules" (
    echo [INFO] Installing frontend dependencies...
    call npm install
)

:: Start services
echo [3/3] Starting services...
echo.
echo   Backend  → http://localhost:8000
echo   API Docs → http://localhost:8000/docs
echo   Frontend → http://localhost:3000
echo.

start "Novel-Backend" cmd /c "cd /d %~dp0backend && uvicorn app.main:app --reload --port 8000"
start "Novel-Frontend" cmd /c "cd /d %~dp0frontend && npm run dev"

timeout /t 5 /nobreak >nul
start "" http://localhost:3000

echo ========================================
echo   All services started!
echo   Close the two terminal windows to stop.
echo ========================================
echo.
pause
