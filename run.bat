@echo off
title AI Code Buddy
cd /d "%~dp0"
echo Installing dependencies...
python -m pip install -r requirements.txt -q
if errorlevel 1 (
  echo Dependency install failed. Check that Python and pip are installed.
  pause
  exit /b 1
)
echo Launching at http://localhost:8501  (Ctrl+C to stop)
python -m streamlit run app.py --server.port 8501 --browser.gatherUsageStats false
pause
