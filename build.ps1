# Builds dist\DesktopCat.exe: one file that runs on any Windows 10/11 PC, no Python needed.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path .venv)) { python -m venv .venv }
.venv\Scripts\python -m pip install -q -r requirements.txt pyinstaller
.venv\Scripts\python -m PyInstaller --noconfirm --clean --onefile --windowed --name DesktopCat `
    --icon "$PSScriptRoot\assets\cat.ico" --add-data "$PSScriptRoot\assets\cat.png;assets" `
    --workpath build --specpath build desktop_cat.pyw
