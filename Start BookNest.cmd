@echo off
setlocal
cd /d "%~dp0"
if not exist "runtime\python.exe" (
    echo Please extract the entire BookNest ZIP first.
    pause
    exit /b 1
)
"runtime\python.exe" -E -s -B start_local.py %*
if errorlevel 1 pause
