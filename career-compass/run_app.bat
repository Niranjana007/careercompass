@echo off
REM Career Compass - start the app (Windows). Press Ctrl+C in this window to stop.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo The app is not set up yet. Please double-click setup_windows.bat first.
  pause
  exit /b 1
)
echo Starting Career Compass... your browser will open at http://localhost:8501
echo Keep this window open while you use the app. Press Ctrl+C here to stop it.
".venv\Scripts\python.exe" -m streamlit run app.py
pause
