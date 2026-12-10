<#
.SYNOPSIS
  End-to-end build pipeline for QELHORA v2.3.0 (PyInstaller QELHORA.exe + QELHORA-Updater.exe -> Inno Setup 6 -> SHA-256).
#>
$ErrorActionPreference = "Stop"

$Version = "2.3.1"
$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
$PyApp = Join-Path $Root "python_app"
$VenvPy = Join-Path $Root ".venv-kbs310\Scripts\python.exe"
$Spec = Join-Path $PyApp "QELHORA.spec"
$UpdaterSpec = Join-Path $PyApp "QELHORA-Updater.spec"
$DistDir = Join-Path $PyApp "dist\QELHORA"
$ExePath = Join-Path $DistDir "QELHORA.exe"
$UpdaterOut = Join-Path $PyApp "dist\QELHORA-Updater.exe"
$IssPath = Join-Path $PSScriptRoot "QELHORA.iss"
$OutInstaller = Join-Path $Root "release\QELHORA-Setup-$Version.exe"

Write-Host "=== [1/6] Checking Python 3.10 Virtual Environment ===" -ForegroundColor Cyan
& $VenvPy --version

Write-Host "=== [2/6] Running Mandatory Pytest & Formula Validation Suite ===" -ForegroundColor Cyan
Push-Location $PyApp
$env:QT_API = "pyside6"
& $VenvPy tools\validate_formula_registry.py
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "Formula registry validation failed!" }
& $VenvPy -m pytest tests -q
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "Pytest failed!" }

Write-Host "=== [3/6] Building PyInstaller --onedir Bundle (QELHORA.exe) ===" -ForegroundColor Cyan
if (Test-Path (Join-Path $PyApp "build\QELHORA")) { Remove-Item -Recurse -Force (Join-Path $PyApp "build\QELHORA") }
if (Test-Path $DistDir) { Remove-Item -Recurse -Force $DistDir }
& $VenvPy -m PyInstaller --clean --noconfirm $Spec
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "PyInstaller QELHORA build failed!" }

Write-Host "=== [4/6] Building Standalone Self-Update Helper (QELHORA-Updater.exe) ===" -ForegroundColor Cyan
if (Test-Path (Join-Path $PyApp "build\QELHORA-Updater")) { Remove-Item -Recurse -Force (Join-Path $PyApp "build\QELHORA-Updater") }
if (Test-Path $UpdaterOut) { Remove-Item -Force $UpdaterOut }
& $VenvPy -m PyInstaller --clean --noconfirm $UpdaterSpec
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "PyInstaller QELHORA-Updater build failed!" }
Copy-Item -Force $UpdaterOut (Join-Path $DistDir "QELHORA-Updater.exe")
Pop-Location

if (-not (Test-Path $ExePath)) { throw "Executable missing at $ExePath" }
if (-not (Test-Path (Join-Path $DistDir "QELHORA-Updater.exe"))) { throw "Updater helper missing!" }
$DistSizeMB = [math]::Round(((Get-ChildItem -Recurse $DistDir | Measure-Object -Property Length -Sum).Sum / 1MB), 2)
Write-Host "PyInstaller bundle ready: $ExePath + QELHORA-Updater.exe (Total folder: $DistSizeMB MB)" -ForegroundColor Green

Write-Host "=== [5/6] Compiling Inno Setup 6 Installer ===" -ForegroundColor Cyan
$Iscc = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) { throw "ISCC.exe (Inno Setup 6) not found!" }

New-Item -ItemType Directory -Force (Join-Path $Root "release") | Out-Null
& $Iscc $IssPath
if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed!" }

Write-Host "=== [6/6] Generating SHA-256 Checksum Files ===" -ForegroundColor Cyan
$hash = (Get-FileHash $OutInstaller -Algorithm SHA256).Hash.ToLower()
"$hash  QELHORA-Setup-$Version.exe" | Out-File -Encoding ascii "$OutInstaller.sha256"
"$hash  QELHORA-Setup-$Version.exe" | Out-File -Encoding ascii (Join-Path $Root "release\SHA256SUMS.txt")
$InstSizeMB = [math]::Round(((Get-Item $OutInstaller).Length / 1MB), 2)
Write-Host "SUCCESS: $OutInstaller ($InstSizeMB MB) | SHA256: $hash" -ForegroundColor Green
