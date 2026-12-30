@echo off
setlocal
cd /d "%~dp0\.."

if not exist "frontend\dist\index.html" (
    echo Frontend build not found. Building now...
    call scripts\build_frontend.bat
)

echo Launching Smart University Timetable Generator...
backend\venv\Scripts\python.exe backend\run_server.py
endlocal
