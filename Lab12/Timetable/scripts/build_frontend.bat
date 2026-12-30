@echo off
setlocal
cd /d "%~dp0\..\frontend"
echo Building production React frontend...
call npm run build
if errorlevel 1 (
    echo [ERROR] Frontend build failed!
    exit /b 1
)
echo Frontend build succeeded: frontend\dist
endlocal
