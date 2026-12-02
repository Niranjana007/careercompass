@echo off
REM ==========================================================
REM  Career Compass - one-time setup for Windows
REM  Double-click this file (or run it from a terminal).
REM ==========================================================
setlocal
cd /d "%~dp0"
echo.
echo === Career Compass setup ===
echo.

REM 1. Find Python (the 'py' launcher first, then 'python')
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (where python >nul 2>nul && set "PY=python")
if not defined PY (
  echo [ERROR] Python was not found.
  echo Install Python 3.10 or newer from https://www.python.org/downloads/
  echo and tick "Add python.exe to PATH" during installation. Then run this file again.
  goto :fail
)
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 (
  echo [ERROR] Python 3.10 or newer is required. Found:
  %PY% --version
  goto :fail
)
echo [1/4] Using:
%PY% --version

REM 2. Create the virtual environment (project-private toolbox)
if not exist ".venv\Scripts\python.exe" (
  echo [2/4] Creating virtual environment .venv ...
  %PY% -m venv .venv
  if errorlevel 1 goto :fail
) else (
  echo [2/4] Virtual environment already exists - reusing it.
)

REM 3. Install the libraries (needs internet)
echo [3/4] Installing libraries - this can take a few minutes ...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements-dev.txt
if errorlevel 1 (
  echo [ERROR] Library installation failed.
  echo  - If the message says "The filename or extension is too long": move this folder to a SHORT
  echo    path such as C:\career-compass, delete the .venv folder inside it, and run this file again.
  echo  - Otherwise check your internet connection or proxy and run this file again.
  goto :fail
)

REM 4. Self-test
echo [4/4] Running the automatic tests ...
".venv\Scripts\python.exe" -m pytest -q
if errorlevel 1 (
  echo [WARNING] Some tests failed. The app may still run - see the troubleshooting section of the PDF guide.
) else (
  echo All tests passed.
)
echo.
echo === Setup complete. Start the app by double-clicking run_app.bat ===
if not defined CC_NO_PAUSE pause
exit /b 0

:fail
echo.
echo Setup did not finish. See the troubleshooting section of the PDF guide.
if not defined CC_NO_PAUSE pause
exit /b 1
