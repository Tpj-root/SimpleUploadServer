@echo off
setlocal
cd /d "%~dp0"

title KMS Simple Upload Server

echo ====================================
echo  KMS Simple Upload Server
echo ====================================
echo.
echo Your LAN IP address(es):
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do (
    echo    http://%%a:8000
)
echo.
echo Open the URL above on your phone's browser.
echo Make sure your phone is on the SAME Wi-Fi as this laptop.
echo.
echo Press Ctrl+C in this window to stop the server.
echo ====================================
echo.

where py >nul 2>nul
if %errorlevel%==0 (
    py server_KMS.py
    goto :done
)

where python >nul 2>nul
if %errorlevel%==0 (
    python server_KMS.py
    goto :done
)

echo.
echo [ERROR] Python was not found in PATH.
echo Install Python from https://www.python.org/downloads/
echo and check "Add Python to PATH" during setup.
echo.
pause
exit /b 1

:done
echo.
echo Server stopped.
pause
endlocal