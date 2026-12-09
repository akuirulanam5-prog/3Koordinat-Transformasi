# Build standalone Windows --onedir executable with PyInstaller
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path "$PSScriptRoot\..").Path
$Py = Join-Path $Root ".venv-kbs310\Scripts\python.exe"
Push-Location (Join-Path $Root "python_app")
& $Py -m PyInstaller --clean --noconfirm "KoordinatBolaLangit.spec"
Pop-Location
