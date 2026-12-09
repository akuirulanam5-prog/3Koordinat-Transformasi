# Run Koordinat Bola Langit v2.0 (Native PySide6 + PyVista/VTK) from source
$Root = (Resolve-Path "$PSScriptRoot\..").Path
$Py = Join-Path $Root ".venv-kbs310\Scripts\python.exe"
$env:QT_API = "pyside6"
$env:PYTHONPATH = Join-Path $Root "python_app"
& $Py (Join-Path $Root "python_app\kbs\main.py")
