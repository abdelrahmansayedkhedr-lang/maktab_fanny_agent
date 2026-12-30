@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"
title وكيل المكتب الفني المحلي - مساحة عمل الوكلاء
echo ============================================
echo   وكيل المكتب الفني المحلي (v3)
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

REM ---------- 2) تثبيت المكتبات ----------
echo جاري التحقق من المكتبات اللازمة...
%PYCMD% -c "import ezdxf, openpyxl, docx" >nul 2>&1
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

REM ---------- 3) فحص ذاتي سريع ----------
echo جاري تشغيل الفحص الذاتي السريع...
%PYCMD% main.py --selftest
if errorlevel 1 (
  echo.
  echo [تنبيه] الفحص الذاتي أبلغ عن مشكلة - التفاصيل في error_log.txt
  echo.
)
echo.

REM ---------- 4) تشغيل مساحة عمل الويب ----------
echo جاري تشغيل مساحة عمل الوكلاء...
echo سيتم فتح المتصفح تلقائيًا على http://127.0.0.1:8765/
echo لإيقاف البرنامج: أغلق هذه النافذة أو اضغط Ctrl+C
echo.
%PYCMD% webapp.py --port 8765
echo.
echo انتهى التشغيل. لو واجهت أي مشكلة، افتح ملف error_log.txt وابعته.
pause
