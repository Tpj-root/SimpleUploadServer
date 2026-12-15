@echo off
setlocal

REM ============================================================
REM  PASTE YOUR PYTHON FOLDER PATH BELOW (between the quotes)
REM  Example:  C:\Python313
REM  Or:       C:\Users\YourName\AppData\Local\Programs\Python\Python313
REM  The folder must contain python.exe  OR  py.exe
REM ============================================================
set "PYTHON_DIR=C:\Python313"
REM ============================================================

title KMS - Add Python to PATH

echo ====================================
echo  Add Python to PATH - KMS Helper
echo ====================================
echo.

REM ------------------------------------------------------------
REM  STEP 1: Is Python ALREADY available in PATH?
REM  If yes -> do nothing. No env var change needed.
REM ------------------------------------------------------------
echo Step 1: Checking if Python is already available...
set "ALREADY_OK=0"

where python >nul 2>nul
if %errorlevel%==0 set "ALREADY_OK=1"

where py >nul 2>nul
if %errorlevel%==0 set "ALREADY_OK=1"

if "%ALREADY_OK%"=="1" (
    echo.
    echo [OK] Python is ALREADY available in PATH.
    echo      No changes needed - environment variable untouched.
    echo.
    echo Detected commands:
    where python 2>nul
    where py 2>nul
    echo.
    python --version 2>nul
    py --version 2>nul
    echo.
    echo ====================================
    echo  DONE - nothing changed.
    echo ====================================
    echo.
    pause
    endlocal
    exit /b 0
)

echo [INFO] Python not found in PATH. Will try to add.
echo.

REM ------------------------------------------------------------
REM  STEP 2: Validate the PYTHON_DIR you entered
REM ------------------------------------------------------------
echo Step 2: Checking the folder you provided...
echo Folder: %PYTHON_DIR%
echo.

if not exist "%PYTHON_DIR%" (
    echo [ERROR] Folder not found.
    echo.
    echo Open the Python folder in File Explorer, click the
    echo address bar, copy the full path, and paste it at the
    echo top of this script (the PYTHON_DIR line).
    echo.
    pause
    exit /b 1
)

REM ------------------------------------------------------------
REM  STEP 3: Does the folder contain python.exe OR py.exe?
REM ------------------------------------------------------------
if exist "%PYTHON_DIR%\python.exe" goto :found_exe
if exist "%PYTHON_DIR%\py.exe"     goto :found_py

echo [ERROR] Neither python.exe nor py.exe found in that folder.
echo Make sure it is the folder that contains python.exe
echo (usually named  Python313, Python312, Python311 ...).
echo.
pause
exit /b 1

:found_exe
echo [OK] python.exe found in folder.
"%PYTHON_DIR%\python.exe" --version
goto :do_path

:found_py
echo [OK] py.exe found in folder.
"%PYTHON_DIR%\py.exe" --version
goto :do_path

:do_path
echo.

REM ------------------------------------------------------------
REM  STEP 4: Add to CURRENT session (so we can test right now)
REM ------------------------------------------------------------
set "PATH=%PATH%;%PYTHON_DIR%"

REM ------------------------------------------------------------
REM  STEP 5: Add to PERMANENT User PATH
REM  Same safe PowerShell method - no truncation, no duplicates.
REM ------------------------------------------------------------
echo Step 3: Adding folder to permanent User PATH...
powershell -NoProfile -Command ^
  "$d = '%PYTHON_DIR%'; " ^
  "$p = [Environment]::GetEnvironmentVariable('Path','User'); " ^
  "if ($p -eq $null) { $p = '' }; " ^
  "$parts = $p.Split(';'); " ^
  "if ($parts -notcontains $d) { " ^
  "  if ($p -eq '') { $n = $d } else { $n = $p + ';' + $d }; " ^
  "  [Environment]::SetEnvironmentVariable('Path', $n, 'User'); " ^
  "  Write-Host '[OK] Added to User PATH.' " ^
  "} else { " ^
  "  Write-Host '[OK] Already present in User PATH. Nothing to do.' " ^
  "}"

echo.
echo Step 4: Verifying in this window...
where python >nul 2>nul
if %errorlevel%==0 (
    echo [OK] python is now available.
    python --version
    goto :done_ok
)

where py >nul 2>nul
if %errorlevel%==0 (
    echo [OK] py is now available.
    py --version
    goto :done_ok
)

echo [WARN] Python still not found in THIS session.
echo        Close this window and open a NEW Command Prompt.
goto :done_ok

:done_ok
echo.
echo ====================================
echo  DONE.
echo  Close this window and open a NEW
echo  Command Prompt to use "python".
echo ====================================
echo.
pause
endlocal