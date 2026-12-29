@echo off
rem Sets up Jarvis on this computer. Double-click to run.
cd /d "%~dp0"
echo This installs Jarvis and downloads about 1.5 GB. Keep this window open.
echo.

if not exist venv (
    py -3.9 -m venv venv 2>nul || python -m venv venv
)
if not exist venv\Scripts\python.exe (
    echo Python was not found. Install Python 3.9 from https://www.python.org and run this again.
    goto failed
)
venv\Scripts\python -c "import sys; sys.exit(sys.version_info[:2] != (3, 9))"
if errorlevel 1 echo Note: Jarvis is tested with Python 3.9. Other versions may not work.

venv\Scripts\python -m pip install --upgrade pip || goto failed
venv\Scripts\python -m pip install --prefer-binary -r requirements.txt || goto failed
venv\Scripts\python -m backend.db || goto failed
venv\Scripts\python -m backend.setup_models || goto failed

if not exist backend\auth\trainer\trainer.yml (
    echo.
    echo Now Jarvis will learn your face. Type 1 when asked for an ID, then look at the camera.
    venv\Scripts\python backend\auth\sample.py || goto failed
    venv\Scripts\python backend\auth\trainer.py || goto failed
)
venv\Scripts\python -m backend.create_shortcut || goto failed

echo.
echo Done. Start Jarvis with the shortcut on your desktop.
pause
exit /b 0

:failed
echo.
echo Setup did not finish. Read the message above, then run setup.bat again.
pause
exit /b 1
