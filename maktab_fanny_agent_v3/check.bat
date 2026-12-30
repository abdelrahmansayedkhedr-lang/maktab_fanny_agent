﻿@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================
echo   فحص سريع - وكيل المكتب الفني (v2)
echo ============================================
echo.
set "PYCMD="
where py >nul 2>&1 && set "PYCMD=py -3"
if not defined PYCMD where python >nul 2>&1 && set "PYCMD=python"
if not defined PYCMD (
  echo [خطأ] بايثون مش موجود أو مش في PATH.
  echo ثبّت بايثون من https://www.python.org/downloads/ مع تفعيل Add python.exe to PATH
  pause
  exit /b 1
)
echo بايثون: %PYCMD%
%PYCMD% -m pip install -q -r requirements.txt
echo جاري الفحص...
%PYCMD% main.py --selftest
echo.
pause
