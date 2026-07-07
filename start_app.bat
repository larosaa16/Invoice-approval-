@echo off
REM ============================================================
REM  Invoice Approvals - start the app
REM  Double-click this file. Leave the black window open while
REM  the app is running. Close the window to stop the app.
REM ============================================================
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo.
    echo  Python is not installed on this computer yet.
    echo  Please follow Step 1 of SETUP_GUIDE.md, then run this again.
    echo.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo First-time setup: preparing the app. This takes a minute or two...
    python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
    ".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt
    echo Setup finished.
)

echo.
echo  ============================================
echo   Invoice Approvals is running.
echo   On this computer:  http://localhost:8000
echo   Keep this window open. Close it to stop.
echo  ============================================
echo.
".venv\Scripts\python.exe" -m waitress --listen=0.0.0.0:8000 app:app
pause
