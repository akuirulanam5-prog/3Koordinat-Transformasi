$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
$stage = Join-Path $PSScriptRoot 'stage'
$stageApp = Join-Path $stage 'app'
$outputDir = Join-Path $PSScriptRoot 'output'
$csc = 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe'

$isccCandidates = @(
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
    'C:\Program Files (x86)\Inno Setup 6\ISCC.exe',
    'C:\Program Files\Inno Setup 6\ISCC.exe'
)
$iscc = $isccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1

if (-not (Test-Path $csc)) { throw "C# compiler not found at $csc" }
if (-not $iscc) { throw "Inno Setup 6 (ISCC.exe) tidak ditemukan." }

Write-Host '[1/4] Memastikan production bundle dist/ mutakhir...'
Push-Location $root
npm.cmd run build
if ($LASTEXITCODE -ne 0) { throw 'Frontend production build gagal.' }
Pop-Location

Write-Host '[2/4] Menyiapkan staging directory...'
if (Test-Path $stage) { Remove-Item -Recurse -Force $stage }
New-Item -ItemType Directory -Force -Path $stageApp | Out-Null
New-Item -ItemType Directory -Force -Path $outputDir | Out-Null
Copy-Item -Recurse -Force (Join-Path $root 'dist\*') $stageApp

Write-Host '[3/4] Mengompilasi Windows Desktop Executable (KoordinatBolaLangit.exe)...'
$launcherCs = Join-Path $PSScriptRoot 'launcher\Program.cs'
$iconFile = Join-Path $root 'src-tauri\icons\icon.ico'
$exeOut = Join-Path $stage 'KoordinatBolaLangit.exe'

& $csc /nologo /optimize+ /target:winexe /platform:anycpu `
    /win32icon:"$iconFile" `
    /out:"$exeOut" `
    /reference:System.dll `
    /reference:System.Core.dll `
    /reference:System.Windows.Forms.dll `
    "$launcherCs"
if ($LASTEXITCODE -ne 0) { throw 'Kompilasi KoordinatBolaLangit.exe gagal.' }

Write-Host "[4/4] Mengompilasi Installer Windows dengan Inno Setup 6 ($iscc)..."
$issFile = Join-Path $PSScriptRoot 'KoordinatBolaLangit.iss'
& $iscc "$issFile"
if ($LASTEXITCODE -ne 0) { throw 'Kompilasi Inno Setup gagal.' }

$installerPath = Join-Path $outputDir 'KoordinatBolaLangit-Setup-1.0.0.exe'
if (-not (Test-Path $installerPath)) { throw 'Installer output tidak ditemukan.' }
$info = Get-Item $installerPath
Write-Host ""
Write-Host "BERHASIL! Installer Windows dibuat:"
Write-Host "  Path : $($info.FullName)"
Write-Host "  Size : $([math]::Round($info.Length / 1MB, 2)) MB"
