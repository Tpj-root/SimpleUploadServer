@echo off
setlocal
cd /d "%~dp0"

title KMS File Download Server

echo ====================================
echo  KMS File Download Server
echo ====================================
echo.
echo Your LAN IP address(es):
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4 Address"') do (
    echo    http://%%a:8001
)
echo.
echo Open the URL above on your phone's browser.
echo Make sure phone is on SAME Wi-Fi as this laptop.
echo.
echo Press Ctrl+C in this window to stop the server.
echo ====================================
echo.

where py >nul 2>nul
if %errorlevel%==0 (
    py Http_server.py
    goto :done
)

where python >nul 2>nul
if %errorlevel%==0 (
    python Http_server.py
    goto :done
)

echo [ERROR] Python not found in PATH.
echo Please install Python from https://www.python.org/downloads/
echo and check "Add Python to PATH" during install.
echo.
pause
exit /b 1

:done
echo.
echo Server stopped.
pause
endlocal