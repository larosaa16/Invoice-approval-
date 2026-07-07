@echo off
REM ============================================================
REM  Invoice Approvals - one-time firewall setup
REM  RIGHT-CLICK this file and choose "Run as administrator".
REM  This lets coworkers' browsers reach the app on port 8000.
REM ============================================================
netsh advfirewall firewall add rule name="Invoice Approvals (port 8000)" dir=in action=allow protocol=TCP localport=8000
if errorlevel 1 (
    echo.
    echo  That didn't work. Make sure you RIGHT-CLICKED this file
    echo  and chose "Run as administrator".
) else (
    echo.
    echo  Done! Coworkers can now reach the app on this computer.
)
echo.
pause
