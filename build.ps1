# Builds dist\DesktopCat.exe: one file that runs on any Windows 10/11 PC, no Python needed.
param([string]$Version = "0.0.0")
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true  # stop when pip or PyInstaller fails (PowerShell 7.4+)
if ($Version -notmatch '^\d+(\.\d+){0,3}$') { throw "Version must look like 1.2.3, not '$Version'" }
Set-Location $PSScriptRoot
if (-not (Test-Path .venv)) { python -m venv .venv }
.venv\Scripts\python -m pip install -q -r requirements.txt pyinstaller

# Product name and version in the exe's properties; SignPath checks them before signing.
$numbers = ((($Version -split '\.') + @(0, 0, 0)) | Select-Object -First 4) -join ', '
New-Item -ItemType Directory -Force build | Out-Null
@"
VSVersionInfo(
  ffi=FixedFileInfo(filevers=($numbers), prodvers=($numbers)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('ProductName', 'Desktop Cat'),
      StringStruct('FileDescription', 'Desktop Cat'),
      StringStruct('ProductVersion', '$Version'),
      StringStruct('FileVersion', '$Version'),
      StringStruct('OriginalFilename', 'DesktopCat.exe')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"@ | Set-Content -Encoding utf8 build\version.txt

.venv\Scripts\python -m PyInstaller --noconfirm --clean --onefile --windowed --name DesktopCat `
    --icon "$PSScriptRoot\assets\cat.ico" --add-data "$PSScriptRoot\assets\cat.png;assets" `
    --version-file "$PSScriptRoot\build\version.txt" --workpath build --specpath build desktop_cat.pyw
