<#
.SYNOPSIS
  End-to-end build pipeline for QELHORA v2.2.0 (PyInstaller --onedir -> Inno Setup 6 -> SHA-256 checksums).
#>
$ErrorActionPreference = "Stop"

$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
$PyApp = Join-Path $Root "python_app"
$VenvPy = Join-Path $Root ".venv-kbs310\Scripts\python.exe"
$Spec = Join-Path $PyApp "QELHORA.spec"
$DistDir = Join-Path $PyApp "dist\QELHORA"
$ExePath = Join-Path $DistDir "QELHORA.exe"
$IssPath = Join-Path $PSScriptRoot "QELHORA.iss"
$OutInstaller = Join-Path $Root "release\QELHORA-Setup-2.2.1.exe"

Write-Host "=== [1/5] Checking Python 3.10 Virtual Environment ===" -ForegroundColor Cyan
& $VenvPy --version

Write-Host "=== [2/5] Running Mandatory Pytest Suite ===" -ForegroundColor Cyan
Push-Location $PyApp
$env:QT_API = "pyside6"
& $VenvPy -m pytest tests -q
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "Pytest failed!" }

Write-Host "=== [3/5] Building PyInstaller --onedir Bundle (QELHORA.exe) ===" -ForegroundColor Cyan
if (Test-Path (Join-Path $PyApp "build\QELHORA")) { Remove-Item -Recurse -Force (Join-Path $PyApp "build\QELHORA") }
if (Test-Path $DistDir) { Remove-Item -Recurse -Force $DistDir }
& $VenvPy -m PyInstaller --clean --noconfirm $Spec
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "PyInstaller build failed!" }
Pop-Location

if (-not (Test-Path $ExePath)) { throw "Executable missing at $ExePath" }
$DistSizeMB = [math]::Round(((Get-ChildItem -Recurse $DistDir | Measure-Object -Property Length -Sum).Sum / 1MB), 2)
Write-Host "PyInstaller bundle ready: $ExePath (Total folder: $DistSizeMB MB)" -ForegroundColor Green

Write-Host "=== [4/5] Compiling Inno Setup 6 Installer ===" -ForegroundColor Cyan
$Iscc = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
    "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) { throw "ISCC.exe (Inno Setup 6) not found!" }

New-Item -ItemType Directory -Force (Join-Path $Root "release") | Out-Null
& $Iscc $IssPath
if ($LASTEXITCODE -ne 0) { throw "Inno Setup compilation failed!" }

Write-Host "=== [5/5] Generating SHA-256 Checksum Files ===" -ForegroundColor Cyan
$hash = (Get-FileHash $OutInstaller -Algorithm SHA256).Hash.ToLower()
"$hash  QELHORA-Setup-2.2.1.exe" | Out-File -Encoding ascii "$OutInstaller.sha256"
"$hash  QELHORA-Setup-2.2.1.exe" | Out-File -Encoding ascii (Join-Path $Root "release\SHA256SUMS.txt")
$InstSizeMB = [math]::Round(((Get-Item $OutInstaller).Length / 1MB), 2)
Write-Host "SUCCESS: $OutInstaller ($InstSizeMB MB) | SHA256: $hash" -ForegroundColor Green
