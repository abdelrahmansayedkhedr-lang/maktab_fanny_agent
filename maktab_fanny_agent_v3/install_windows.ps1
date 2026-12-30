# ERTH Windows Installer (PowerShell)
$ErrorActionPreference = "Stop"
Write-Host "=== تثبيت منصة ERTH على ويندوز ===" -ForegroundColor Cyan

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error "Python غير مثبت. ثبّت Python 3.11+ وأضفه إلى PATH ثم أعد التشغيل."
}

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements.txt

Write-Host "تشغيل الفحص الذاتي..." -ForegroundColor Yellow
.\.venv\Scripts\python.exe main.py --selftest

Write-Host "جاهز! شغّل run.bat لبدء ERTH (أو run.bat --lan للربط مع هاتف أندرويد)." -ForegroundColor Green
