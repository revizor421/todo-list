@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv || python -m venv .venv || goto fail
)
".venv\Scripts\python.exe" -c "from PyQt6 import QtWidgets, QtSvg" 2>nul || ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
".venv\Scripts\python.exe" app.py || goto fail
exit /b 0
:fail
echo Install Python 3.10+ and check your internet connection.
pause
exit /b 1
