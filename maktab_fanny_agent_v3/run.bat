@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"
title وكيل المكتب الفني المحلي (v5 — كمبيوتر + موبايل أندرويد)
echo ============================================
echo   وكيل المكتب الفني المحلي (v5 Android/PWA)
echo ============================================
echo.

REM ---------- 1) إيجاد بايثون: py launcher ثم python ----------
set "PYCMD="
where py >nul 2>&1
if not errorlevel 1 (
  py -3 --version >nul 2>&1
  if not errorlevel 1 set "PYCMD=py -3"
)
if not defined PYCMD (
  where python >nul 2>&1
  if not errorlevel 1 set "PYCMD=python"
)
if not defined PYCMD (
  echo [خطأ] بايثون مش متثبت على الجهاز، أو مش مضاف لمسار PATH.
  echo.
  echo الحل:
  echo   1- حمّل بايثون من https://www.python.org/downloads/
  echo   2- أثناء التثبيت علّم على خيار:  Add python.exe to PATH
  echo   3- اقفل النافذة دي وافتح run.bat تاني.
  pause
  exit /b 1
)
echo تم العثور على بايثون: %PYCMD%
%PYCMD% --version
echo.

if exist .venv\Scripts\python.exe set "PYCMD=.venv\Scripts\python.exe"
REM ---------- 2) تثبيت المكتبات ----------
echo جاري التحقق من المكتبات اللازمة...
%PYCMD% -c "import ezdxf, openpyxl, docx, matplotlib, pypdf, win32com" >nul 2>&1
if errorlevel 1 (
  echo المكتبات مش كاملة - جاري تثبيتها الآن ^(قد تأخذ دقيقة^)...
  %PYCMD% -m pip install --upgrade pip
  %PYCMD% -m pip install -r requirements.txt
  if errorlevel 1 (
    echo.
    echo [خطأ] التثبيت فشل. تحقق من الاتصال بالإنترنت ثم أعد المحاولة.
    pause
    exit /b 1
  )
  echo تم تثبيت المكتبات بنجاح.
) else (
  echo المكتبات موجودة وجاهزة.
)
echo.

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
