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
    echo [INFO] .env created. Please edit it with your DeepSeek API key and MySQL settings.
    echo.
)

:: Start MySQL
echo [1/4] Starting MySQL via Docker...
docker-compose up -d mysql 2>nul
if errorlevel 1 (
    echo [ERROR] Docker is not running. Please start Docker Desktop first.
    pause
    exit /b 1
)
echo [OK] MySQL container started.

:: Wait for MySQL to be ready
echo [2/4] Waiting for MySQL to be ready...
:wait_mysql
docker exec novel_mysql mysqladmin ping -h localhost --silent 2>nul
if errorlevel 1 (
    timeout /t 2 /nobreak >nul
    goto wait_mysql
)
echo [OK] MySQL is ready.

:: Create tables
echo [3/4] Creating database tables...
cd /d "%~dp0backend"
python -c "from app.database import engine, Base; from app.models import *; Base.metadata.create_all(bind=engine); print('Tables OK')" 2>nul
if errorlevel 1 (
    echo [ERROR] Failed to create tables. Check MySQL connection in .env
    cd /d "%~dp0"
    pause
    exit /b 1
)
echo [OK] Tables created.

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
echo [4/4] Starting services...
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
