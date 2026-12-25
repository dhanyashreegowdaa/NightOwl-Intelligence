# NightOwl Intelligence - Safe Startup Script (FastAPI + React/Vite)
# Compatible with Windows PowerShell 5.1 and PowerShell 7+
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$DbPath = Join-Path $RepoRoot "data\processed\nightowl.duckdb"
$RawOrders = Join-Path $RepoRoot "data\raw\orders.csv"
$FrontendDir = Join-Path $RepoRoot "frontend"

if (-not (Test-Path -LiteralPath $PythonExe)) {
    Write-Error "Missing .venv at $PythonExe. Run .\scripts\setup.ps1 first."
    exit 1
}
if (-not (Test-Path -LiteralPath $DbPath)) {
    Write-Error "Missing DuckDB warehouse at $DbPath. Restore data/processed/ or rebuild per PORTABLE_SETUP.md."
    exit 1
}
if (-not (Test-Path -LiteralPath $RawOrders)) {
    Write-Warning "data/raw/orders.csv not found - analytical UI works via DuckDB, but raw rebuilds and Q11 require data/raw/."
}

$EscRepoRoot = $RepoRoot.Replace("'", "''")
$EscPythonExe = $PythonExe.Replace("'", "''")
$EscFrontendDir = $FrontendDir.Replace("'", "''")
$PsExe = if (Get-Command pwsh -ErrorAction SilentlyContinue) { "pwsh" } else { "powershell" }

$Busy8000 = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
$Busy5173 = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue

if ($Busy8000) {
    Write-Warning "Port 8000 is already listening (PID $($Busy8000[0].OwningProcess)). Skipping duplicate FastAPI launch."
} else {
    Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
    Start-Process $PsExe -ArgumentList "-NoExit", "-Command", "Set-Location -LiteralPath '$EscRepoRoot'; & '$EscPythonExe' -m uvicorn api.main:app --host 127.0.0.1 --port 8000"
}

Start-Sleep -Seconds 2

if ($Busy5173) {
    Write-Warning "Port 5173 is already listening (PID $($Busy5173[0].OwningProcess)). Skipping duplicate Vite launch."
} else {
    Write-Host "Starting React frontend on http://localhost:5173 ..." -ForegroundColor Green
    Start-Process $PsExe -ArgumentList "-NoExit", "-Command", "Set-Location -LiteralPath '$EscFrontendDir'; npm run dev"
}

Write-Host "`nNightOwl Intelligence URLs:" -ForegroundColor Green
Write-Host "  Frontend UI (dev) : http://localhost:5173"
Write-Host "  Single-origin app : http://127.0.0.1:8000"
Write-Host "  API Health        : http://127.0.0.1:8000/api/v1/health"
Write-Host "  API Docs          : http://127.0.0.1:8000/docs"
Write-Host "  Fallback          : .\.venv\Scripts\python.exe -m streamlit run app.py"
