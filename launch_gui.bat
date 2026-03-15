@echo off
setlocal

REM Security assumption: this launcher executes only local project code from this folder.
REM It does not inject or execute untrusted user-provided commands.

set PROJECT_ROOT=%~dp0
cd /d "%PROJECT_ROOT%"

where python >nul 2>nul
if errorlevel 1 (
    echo Python is not installed or not on PATH.
    pause
    exit /b 1
)

echo Starting Invoice Structurer API...
start "Invoice Structurer API" cmd /k "cd /d "%PROJECT_ROOT%" && python -m uvicorn app.main:app --reload --app-dir src"

timeout /t 2 >nul

echo Starting Invoice Structurer GUI...
start "Invoice Structurer GUI" cmd /k "cd /d "%PROJECT_ROOT%" && python -m agent.gui"

echo.
echo Launched. Keep both windows open while processing documents.
endlocal
