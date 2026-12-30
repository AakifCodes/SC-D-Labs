@echo off
setlocal
cd /d "%~dp0\.."
set "ROOT_DIR=%CD%"

echo [1/2] Building production React frontend...
call scripts\build_frontend.bat
if errorlevel 1 exit /b 1

echo [2/2] Packaging Windows executable with PyInstaller...
cd backend
venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --distpath "%ROOT_DIR%" smart_timetable.spec
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed!
    exit /b 1
)
cd /d "%ROOT_DIR%"

echo Removing obsolete PyInstaller and frontend build outputs...
if exist "backend\build\" rmdir /s /q "backend\build"
if exist "backend\dist\SmartTimetable\" rmdir /s /q "backend\dist\SmartTimetable"
if exist "backend\dist\" rmdir /s /q "backend\dist"
if exist "frontend\dist\" rmdir /s /q "frontend\dist"
if errorlevel 1 (
    echo [ERROR] Build output cleanup failed.
    exit /b 1
)

echo.
echo Build complete! Single-file executable: SmartTimetable.exe
echo Run SmartTimetable.exe to launch.
endlocal
