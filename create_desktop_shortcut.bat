@echo off
setlocal

set PROJECT_ROOT=%~dp0
cd /d "%PROJECT_ROOT%"

where powershell >nul 2>nul
if errorlevel 1 (
    echo PowerShell is not available.
    pause
    exit /b 1
)

echo Creating desktop shortcut...
powershell -NoProfile -ExecutionPolicy Bypass -File "%PROJECT_ROOT%scripts\create_desktop_shortcut.ps1"
if errorlevel 1 (
    echo Failed to create shortcut.
    pause
    exit /b 1
)

echo Desktop shortcut created successfully.
pause
endlocal
