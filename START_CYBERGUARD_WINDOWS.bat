@echo off
setlocal
title CyberGuard AI - Windows Launcher
cd /d "%~dp0"

echo ============================================
echo  CYBERGUARD AI - Windows Launcher
echo  See Threats. Understand Risk. Stay Protected.
echo ============================================
echo.

where py >nul 2>nul
if %errorlevel%==0 (
  set "PY=py -3"
) else (
  where python >nul 2>nul
  if errorlevel 1 (
    echo [ERROR] Python was not found.
    echo Install Python 3.12 from https://www.python.org/downloads/
    echo Tick "Add python.exe to PATH" during installation, then run this file again.
    pause
    exit /b 1
  )
  set "PY=python"
)

where npm >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Node.js / npm was not found.
  echo Install Node.js 20 LTS or newer from https://nodejs.org/
  echo Then run this file again.
  pause
  exit /b 1
)

echo [1/5] Checking Python and Node versions...
%PY% --version
node --version
npm --version
echo.

if not exist "backend\.venv\Scripts\python.exe" (
  echo [2/5] Creating Python virtual environment...
  %PY% -m venv backend\.venv
  if errorlevel 1 goto :fail
) else (
  echo [2/5] Python virtual environment already exists.
)

echo [3/5] Installing backend packages - first run can take a few minutes...
backend\.venv\Scripts\python.exe -m pip install --upgrade pip
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if errorlevel 1 goto :fail

if not exist "backend\cyberguard.db" (
  echo Seeding roles and model...
  pushd backend
  .venv\Scripts\python.exe seed.py
  popd
) else (
  echo Database already exists - skipping seed.
)

if not exist "frontend\.env.local" copy /y "frontend\.env.example" "frontend\.env.local" >nul

if not exist "frontend\node_modules" (
  echo [4/5] Installing frontend packages - first run can take a few minutes...
  pushd frontend
  call npm install
  if errorlevel 1 (
    popd
    goto :fail
  )
  popd
) else (
  echo [4/5] Frontend packages already installed.
)

echo [5/5] Starting backend and frontend in separate windows...
start "CyberGuard AI Backend - http://localhost:8000" cmd /k "cd /d ""%~dp0backend"" && .venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"
timeout /t 5 /nobreak >nul
start "CyberGuard AI Frontend - http://localhost:3000" cmd /k "cd /d ""%~dp0frontend"" && npm run dev"
timeout /t 8 /nobreak >nul
start "" "http://localhost:3000"

echo.
echo CyberGuard AI is starting.
echo Website : http://localhost:3000
echo API docs: http://localhost:8000/docs
echo Login   : register in the browser - the first account becomes Administrator.
echo.
echo Keep the Backend and Frontend windows open while using the site.
echo Press Ctrl+C in each of those windows to stop it.
echo.
pause
exit /b 0

:fail
echo.
echo [ERROR] Setup failed. Read the error above, fix it, then run this file again.
echo Tip: Python 3.12 and Node.js 20 LTS are the safest versions for this project.
pause
exit /b 1
