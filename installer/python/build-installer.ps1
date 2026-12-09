<#
.SYNOPSIS
  End-to-end build pipeline for Koordinat Bola Langit v2.0.0 (Python 3.10 + PyInstaller + Inno Setup 6).
#>
$ErrorActionPreference = "Stop"

$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
$PyApp = Join-Path $Root "python_app"
$VenvPy = Join-Path $Root ".venv-kbs310\Scripts\python.exe"
$Spec = Join-Path $PyApp "KoordinatBolaLangit.spec"
$DistDir = Join-Path $PyApp "dist\KoordinatBolaLangit"
$ExePath = Join-Path $DistDir "KoordinatBolaLangit.exe"
$IssPath = Join-Path $PSScriptRoot "KoordinatBolaLangit-Python.iss"
$OutInstaller = Join-Path $Root "release\KoordinatBolaLangit-Setup-2.1.0.exe"

Write-Host "=== [1/5] Checking Python 3.10 Virtual Environment ===" -ForegroundColor Cyan
if (-not (Test-Path $VenvPy)) { throw "Virtual environment not found at $VenvPy" }
& $VenvPy --version

Write-Host "=== [2/5] Running Mandatory Pytest Suite ===" -ForegroundColor Cyan
Push-Location $PyApp
$env:QT_API = "pyside6"
& $VenvPy -m pytest tests -q
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "Pytest failed!" }

Write-Host "=== [3/5] Building PyInstaller --onedir Bundle ===" -ForegroundColor Cyan
if (Test-Path (Join-Path $PyApp "build")) { Remove-Item -Recurse -Force (Join-Path $PyApp "build") }
if (Test-Path (Join-Path $PyApp "dist")) { Remove-Item -Recurse -Force (Join-Path $PyApp "dist") }
& $VenvPy -m PyInstaller --clean --noconfirm $Spec
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "PyInstaller build failed!" }
Pop-Location

if (-not (Test-Path $ExePath)) { throw "Executable missing at $ExePath" }
$DistSizeMB = [math]::Round(((Get-ChildItem -Recurse $DistDir | Measure-Object -Property Length -Sum).Sum / 1MB), 2)
Write-Host "PyInstaller bundle ready: $ExePath (Total folder: $DistSizeMB MB)" -ForegroundColor Green

Write-Host "=== [4/5] Locating Inno Setup 6 Compiler (ISCC.exe) ===" -ForegroundColor Cyan
$IsccCandidates = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
)
$Iscc = $IsccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) { throw "ISCC.exe (Inno Setup 6) not found!" }
Write-Host "Found ISCC: $Iscc"

Write-Host "=== [5/5] Compiling Windows Installer ===" -ForegroundColor Cyan
New-Item -ItemType Directory -Force (Join-Path $Root "release") | Out-Null
& $Iscc $IssPath
if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed!" }

if (-not (Test-Path $OutInstaller)) { throw "Expected installer missing at $OutInstaller" }
$InstSizeMB = [math]::Round(((Get-Item $OutInstaller).Length / 1MB), 2)
Write-Host "SUCCESS: Installer built at $OutInstaller ($InstSizeMB MB)" -ForegroundColor Green
