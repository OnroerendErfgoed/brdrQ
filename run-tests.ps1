param(
    [string[]]$Tests = @(),
    [string]$QgisRoot = "C:\Program Files\QGIS 3.38.1"
)

# Runs the brdrQ tests with the Python of a QGIS 3 install on Windows.
# python-qgis.bat sets up the QGIS environment (PYTHONHOME, PATH, PROJ, ...);
# calling bin\python.exe directly fails outside an OSGeo4W shell.

$ErrorActionPreference = "Stop"

$pythonQgis = Join-Path $QgisRoot "bin\python-qgis.bat"
if (-not (Test-Path $pythonQgis)) {
    throw "python-qgis.bat not found: $pythonQgis (pass -QgisRoot, e.g. 'C:\Program Files\QGIS 3.44.7')"
}

if ($Tests.Count -eq 0) {
    $Tests = Get-ChildItem -Path "plugin/brdrq/test" -Filter "test_*.py" |
        Sort-Object Name |
        ForEach-Object { $_.FullName }
}

# Do not let another Python installation leak into the QGIS interpreter.
Remove-Item Env:PYTHONHOME, Env:PYTHONPATH -ErrorAction SilentlyContinue

Write-Host "Using QGIS: $QgisRoot"
Write-Host "Running tests:" ($Tests -join ", ")

& $pythonQgis -m pytest -p no:cacheprovider @Tests
$exitCode = $LASTEXITCODE

if ($exitCode -ne 0) {
    throw "pytest failed with exit code $exitCode"
}

Write-Host "Tests passed."
