$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
function Invoke-Checked {
    param([string]$Exe, [string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Failed $Exe" }
}
if (!(Test-Path .venv\Scripts\python.exe)) { Invoke-Checked py @("-3","-m","venv",".venv") }
$python = ".venv\Scripts\python.exe"
Invoke-Checked $python @("-m","pip","install","-r","requirements.txt","pystray","pillow")
Invoke-Checked $python @("-c","import secrets,pathlib;p=pathlib.Path('.access_token');p.exists() or p.write_text(secrets.token_urlsafe(32),encoding='ascii')")
Invoke-Checked $python @("main.py","--selftest")
Get-ChildItem "$env:ProgramFiles\Autodesk\Revit 20*" -Directory -ErrorAction SilentlyContinue | ForEach-Object {
    if ($_.Name -match '^Revit (202[2-6])$' -and (Test-Path "$($_.FullName)\RevitAPI.dll")) {
        $year = $_.Name.Substring(6)
        $dest = "$env:APPDATA\Autodesk\Revit\Addins\$year"
        $bin = "$dest\ERTH"
        try {
            Invoke-Checked dotnet @("build","revit_addin\MaktabFannyBridge.csproj","-c","Release","-p:RevitYear=$year","-p:RevitDir=$($_.FullName)","-o",$bin)
            [xml]$manifest = Get-Content "revit_addin\MaktabFannyBridge.addin" -Raw
            $manifest.RevitAddIns.AddIn.Assembly = "$bin\MaktabFannyBridge.dll"
            $manifest.Save("$dest\MaktabFannyBridge.addin")
            Write-Host "ERTH add-in installed for Revit $year"
        } catch { Write-Warning "Revit $year add-in not installed. $_" }
    }
}
Write-Host "Launch desktop.bat or run.bat"
