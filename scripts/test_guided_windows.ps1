# Run from a checkout on Windows, using a temporary Qt offscreen platform.
# Does not launch Mizansen, access user photos, or write to the user database.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Push-Location $root
$previous = $env:QT_QPA_PLATFORM
try {
    $env:QT_QPA_PLATFORM = 'offscreen'
    python -c "import PySide6; print('PySide6 available')"
    if ($LASTEXITCODE -ne 0) { throw 'PySide6 is required. Install the project dependencies first.' }
    python -m unittest discover -s tests -p 'test_guided_qt_smoke.py' -v
    if ($LASTEXITCODE -ne 0) { throw 'Qt smoke tests failed.' }
} finally {
    if ($null -eq $previous) { Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue }
    else { $env:QT_QPA_PLATFORM = $previous }
    Pop-Location
}
