# NightOwl Intelligence — Safe Startup Script (FastAPI + React/Vite)
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$DbPath = Join-Path $RepoRoot "data\processed\nightowl.duckdb"
$RawOrders = Join-Path $RepoRoot "data\raw\orders.csv"
$FrontendDir = Join-Path $RepoRoot "frontend"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Missing .venv at $PythonExe. Run .\scripts\setup.ps1 first."
    exit 1
}
if (-not (Test-Path $DbPath)) {
    Write-Error "Missing DuckDB warehouse at $DbPath. Restore data/processed/ or rebuild per PORTABLE_SETUP.md."
    exit 1
}
if (-not (Test-Path $RawOrders)) {
    Write-Warning "data/raw/orders.csv not found — analytical UI works via DuckDB, but raw rebuilds & Q11 require data/raw/."
}

$Busy8000 = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
$Busy5173 = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue
if ($Busy8000) { Write-Warning "Port 8000 is already listening (PID $($Busy8000[0].OwningProcess)). Skipping duplicate FastAPI launch." }
else {
    Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$RepoRoot'; & '$PythonExe' -m uvicorn api.main:app --host 127.0.0.1 --port 8000"
}

Start-Sleep -Seconds 2

if ($Busy5173) { Write-Warning "Port 5173 is already listening (PID $($Busy5173[0].OwningProcess)). Skipping duplicate Vite launch." }
else {
    Write-Host "Starting React frontend on http://localhost:5173 ..." -ForegroundColor Green
    Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$FrontendDir'; npm run dev"
}

Write-Host "`nNightOwl Intelligence URLs:" -ForegroundColor Green
Write-Host "  Frontend UI : http://localhost:5173"
Write-Host "  API Health  : http://127.0.0.1:8000/api/v1/health"
Write-Host "  API Docs    : http://127.0.0.1:8000/docs"
Write-Host "  Fallback    : .\.venv\Scripts\python.exe -m streamlit run app.py"
