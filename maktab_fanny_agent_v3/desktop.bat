@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
call setup_python.bat desktop
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -c "import socket; s=socket.socket(); s.bind(('127.0.0.1',8765)); s.close()"
if errorlevel 1 (
    echo Port 8765 is in use. Close any running ERTH session and try again.
    goto failed
)
start "ERTH" ".venv\Scripts\pythonw.exe" desktop.py
exit /b 0
:failed
pause
exit /b 1