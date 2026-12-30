@echo off
setlocal
cd /d "%~dp0\.."

echo [1/2] Building production React frontend...
call scripts\build_frontend.bat
if errorlevel 1 exit /b 1

echo [2/2] Packaging Windows executable with PyInstaller...
cd backend
venv\Scripts\pyinstaller.exe --noconfirm --clean smart_timetable.spec
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed!
    exit /b 1
)

echo.
echo Build complete! Executable folder: backend\dist\SmartTimetable\
echo Run backend\dist\SmartTimetable\SmartTimetable.exe to launch.
endlocal
