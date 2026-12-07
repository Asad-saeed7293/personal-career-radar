@echo off
REM ============================================================
REM  Personal Career Radar - one-click launcher
REM  Starts the backend (FastAPI, port 8000) and the frontend
REM  (Next.js, port 3000) together by running start.ps1.
REM  Double-click this file, or run it from a terminal.
REM  Press Ctrl+C in the window to stop both services.
REM ============================================================

setlocal
cd /d "%~dp0"

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"
set "EXITCODE=%ERRORLEVEL%"

if not "%EXITCODE%"=="0" (
  echo.
  echo Startup exited with code %EXITCODE%. Review the messages above and the .startup-logs folder.
)

echo.
echo Services have stopped. Press any key to close this window.
pause >nul
endlocal & exit /b %EXITCODE%
