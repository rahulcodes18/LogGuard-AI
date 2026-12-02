$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

Write-Host "AI Log Anomaly Detector - Windows setup" -ForegroundColor Cyan
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) { throw "Python was not found on PATH." }
$version = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')"
Write-Host "Detected Python $version"
$parts = $version.Split(".")
if ([int]$parts[0] -ne 3 -or [int]$parts[1] -lt 11 -or [int]$parts[1] -gt 11) {
    throw "Python 3.11 is required."
}

$venv = Join-Path $ProjectRoot "venv"
if (-not (Test-Path (Join-Path $venv "Scripts\python.exe"))) {
    Write-Host "Creating virtual environment..."
    python -m venv $venv
}
$pythonExe = Join-Path $venv "Scripts\python.exe"
& $pythonExe -m pip install --upgrade pip setuptools wheel
& $pythonExe -m pip install -r (Join-Path $ProjectRoot "requirements-windows.txt")
& $pythonExe -m pip install -e $ProjectRoot
& $pythonExe -m pip install "itsdangerous==1.1.0"

New-Item -ItemType Directory -Force (Join-Path $ProjectRoot "data") | Out-Null
New-Item -ItemType Directory -Force (Join-Path $ProjectRoot "reports") | Out-Null
New-Item -ItemType Directory -Force (Join-Path $ProjectRoot "models") | Out-Null

Write-Host ""
Write-Host "Setup complete." -ForegroundColor Green
Write-Host "Start the dashboard with:"
Write-Host ".\run.ps1" -ForegroundColor Yellow
