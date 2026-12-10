$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    Write-Host "Creating virtual environment..." -ForegroundColor Cyan
    py -3 -m venv .venv
}

Write-Host "Checking Flask..." -ForegroundColor Cyan
& $venvPython -c "import flask" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing Flask..." -ForegroundColor Cyan
    & $venvPython -m pip install Flask
}

Write-Host "Starting Expense Tracker at http://127.0.0.1:5000" -ForegroundColor Green
& $venvPython -m flask --app expensetracker.app run --debug --host 127.0.0.1 --port 5000
