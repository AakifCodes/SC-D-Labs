@echo off
setlocal
cd /d "%~dp0\.."

echo === Smart University Timetable Generator: Setup ===
if not exist "backend\venv\Scripts\python.exe" (
    echo [1/4] Creating Python virtual environment...
    python -m venv backend\venv
)

echo [2/4] Installing backend dependencies...
backend\venv\Scripts\python.exe -m pip install --upgrade pip
backend\venv\Scripts\pip.exe install -r backend\requirements.txt

echo [3/4] Installing frontend dependencies...
cd frontend
call npm install
cd ..

echo [4/4] Building production frontend...
call scripts\build_frontend.bat

echo.
echo Setup complete! Run scripts\run.bat to launch the application.
endlocal
