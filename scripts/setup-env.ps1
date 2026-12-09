# Setup isolated Python 3.10 virtual environment for Koordinat Bola Langit v2.0
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path "$PSScriptRoot\..").Path
$Venv = Join-Path $Root ".venv-kbs310"
if (-not (Test-Path $Venv)) {
    py -3.10 -m venv $Venv
}
$Py = Join-Path $Venv "Scripts\python.exe"
& $Py -m pip install --upgrade pip
& $Py -m pip install --prefer-binary -r (Join-Path $Root "python_app\requirements.txt")
Write-Host "Environment ready at $Venv" -ForegroundColor Green
