@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto check
py -3.12 -m venv .venv 2>nul
if not errorlevel 1 goto check
py -3 -m venv .venv 2>nul
if not errorlevel 1 goto check
python -m venv .venv
if errorlevel 1 goto failed
:check
"%PY%" -c "import sys; sys.exit(sys.version_info < (3,10))"
if errorlevel 1 goto failed
set "EXTRA="
set "MODULES=ezdxf, openpyxl, docx, matplotlib, pypdf, win32com"
if /i "%~1"=="desktop" (
    set "EXTRA=pystray pillow"
    set "MODULES=%MODULES%, pystray, PIL.Image"
)
"%PY%" -c "import %MODULES%" >nul 2>&1
if not errorlevel 1 exit /b 0
echo ERTH - Installing dependencies in .venv ...
"%PY%" -m pip install -r requirements.txt %EXTRA%
if errorlevel 1 goto failed
"%PY%" -c "import %MODULES%"
if not errorlevel 1 exit /b 0
:failed
echo Setup failed. Install Python 3.12 with PATH enabled and check your internet connection.
exit /b 1