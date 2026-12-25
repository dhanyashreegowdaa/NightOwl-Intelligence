# NightOwl Intelligence - Local Launcher (FastAPI + React/Vite)
# Run from the repository root in Windows PowerShell:
#   .\start_app.ps1
# Press Ctrl+C in each opened window (or close them) to stop the servers.

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"
$FrontendDir = Join-Path $RepoRoot "frontend"

if (-not (Test-Path $PythonExe)) {
    Write-Error "Virtual environment not found at $PythonExe"
    exit 1
}

$EscRepoRoot = $RepoRoot.Replace("'", "''")
$EscPythonExe = $PythonExe.Replace("'", "''")
$EscFrontendDir = $FrontendDir.Replace("'", "''")
$PsExe = if (Get-Command pwsh -ErrorAction SilentlyContinue) { "pwsh" } else { "powershell" }

Write-Host "Starting NightOwl Intelligence FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
Start-Process $PsExe -ArgumentList "-NoExit", "-Command", "Set-Location -LiteralPath '$EscRepoRoot'; & '$EscPythonExe' -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload"

Start-Sleep -Seconds 2

Write-Host "Starting NightOwl Intelligence React frontend on http://localhost:5173 ..." -ForegroundColor Green
Start-Process $PsExe -ArgumentList "-NoExit", "-Command", "Set-Location -LiteralPath '$EscFrontendDir'; npm run dev"

Write-Host "`nReady!" -ForegroundColor Green
Write-Host "  Frontend UI : http://localhost:5173"
Write-Host "  FastAPI Docs: http://127.0.0.1:8000/docs"
Write-Host "  Streamlit fallback: .\.venv\Scripts\python.exe -m streamlit run app.py"
