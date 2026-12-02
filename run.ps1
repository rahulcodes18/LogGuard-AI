$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$pythonExe = Join-Path $ProjectRoot "venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    throw "Virtual environment not found. Run .\setup.ps1 first."
}

$version = & $pythonExe -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')"
if (-not $version.StartsWith("3.11.")) {
    throw "The existing virtual environment must use Python 3.11. Found $version."
}

$missing = & $pythonExe -c "import importlib.util; modules=['numpy','pandas','gensim','sompy','flask','sqlalchemy','streamlit','plotly','joblib']; print(','.join(name for name in modules if importlib.util.find_spec(name) is None))"
if ($LASTEXITCODE -ne 0) { throw "Could not check installed Python dependencies." }
if ($missing) { throw "Required packages are missing: $missing. Run .\setup.ps1." }

$env:LAD_STORAGE_DATASOURCE = "local"
$env:LAD_STORAGE_DATASINK = "local"
$env:CUSTOMER_ID = if ($env:CUSTOMER_ID) { $env:CUSTOMER_ID } else { "LOCAL-DEMO" }
$env:SQL_CONNECT = if ($env:SQL_CONNECT) { $env:SQL_CONNECT } else { "sqlite:///$($ProjectRoot.Replace('\','/'))/data/feedback.db" }

New-Item -ItemType Directory -Force (Join-Path $ProjectRoot "data") | Out-Null
New-Item -ItemType Directory -Force (Join-Path $ProjectRoot "reports") | Out-Null
New-Item -ItemType Directory -Force (Join-Path $ProjectRoot "models") | Out-Null

Write-Host ""
Write-Host "Starting AI Log Anomaly Detector..." -ForegroundColor Cyan
Write-Host "Dashboard: http://localhost:8501"
& $pythonExe -m streamlit run (Join-Path $ProjectRoot "dashboard.py") --server.address 127.0.0.1 --server.port 8501
