@echo off
chcp 65001 >nul
setlocal
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"
title ERTH 1.2
echo ERTH 1.2
call setup_python.bat
if errorlevel 1 (
  pause
  exit /b 1
)
set "PYCMD=.venv\Scripts\python.exe"
REM ---------- 3) اختيار وضع التشغيل ----------
echo اختر وضع التشغيل:
echo   [1] الكمبيوتر فقط  ^(127.0.0.1 - الافتراضي الآمن^)
echo   [2] الكمبيوتر + موبايل أندرويد على نفس الواي فاي  ^(--lan مع رمز دخول^)
echo.
set "MODE=1"
set /p "MODE=اكتب 1 أو 2 ثم اضغط Enter [1]: "

echo.
if "%MODE%"=="2" (
  echo جاري التشغيل في وضع الكمبيوتر + موبايل أندرويد ^(LAN محمي برمز^)...
  echo انسخ الرابط الكامل الذي سيظهر بالأسفل وافتحه من Chrome على موبايلك.
  echo لإيقاف البرنامج: أغلق هذه النافذة أو اضغط Ctrl+C
  echo.
  %PYCMD% webapp.py --port 8765 --lan
) else (
  echo جاري التشغيل في وضع الكمبيوتر فقط...
  echo سيتم فتح المتصفح تلقائيًا على http://127.0.0.1:8765/
  echo لإيقاف البرنامج: أغلق هذه النافذة أو اضغط Ctrl+C
  echo.
  %PYCMD% webapp.py --port 8765
)
echo.
echo انتهى التشغيل. لو واجهت أي مشكلة، افتح ملف error_log.txt وابعته.
pause