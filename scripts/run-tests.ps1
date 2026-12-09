# Run full pytest + pytest-qt scientific and GUI test suite
$Root = (Resolve-Path "$PSScriptRoot\..").Path
$Py = Join-Path $Root ".venv-kbs310\Scripts\python.exe"
$env:QT_API = "pyside6"
Push-Location (Join-Path $Root "python_app")
& $Py -m pytest tests -v
$code = $LASTEXITCODE
Pop-Location
exit $code
