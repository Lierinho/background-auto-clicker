# Gera dist\AutoClicker.exe (interface gráfica).
# Uso:  powershell -ExecutionPolicy Bypass -File build.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path .venv)) { py -m venv .venv }
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install --quiet --disable-pip-version-check -r requirements.txt

New-Item -ItemType Directory -Force assets | Out-Null
& $py -m autoclicker.icone assets\icone.ico

& $py -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name AutoClicker --icon assets\icone.ico gui.py

Write-Host "`nPronto: dist\AutoClicker.exe"
