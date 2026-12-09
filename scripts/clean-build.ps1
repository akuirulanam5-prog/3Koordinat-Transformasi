# Clean temporary PyInstaller build artifacts
$Root = (Resolve-Path "$PSScriptRoot\..").Path
foreach ($p in @("python_app\build", "python_app\dist", "python_app\.pytest_cache")) {
    $full = Join-Path $Root $p
    if (Test-Path $full) { Remove-Item -Recurse -Force $full }
}
Write-Host "Build artifacts cleaned." -ForegroundColor Yellow
