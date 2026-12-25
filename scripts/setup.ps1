# NightOwl Intelligence — Environment Setup Helper (Windows PowerShell)
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

Write-Host "=== NightOwl Intelligence Setup ===" -ForegroundColor Cyan

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating Python virtual environment (.venv)..." -ForegroundColor Yellow
    python -m venv .venv
}

Write-Host "Installing Python dependencies from requirements.txt..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

if (Test-Path "frontend\package-lock.json") {
    Write-Host "Installing locked frontend dependencies (npm ci)..." -ForegroundColor Cyan
    Push-Location frontend
    npm ci
    Pop-Location
}

if (-not (Test-Path ".env") -and (Test-Path ".env.example")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created local .env from .env.example (default: RESEARCH_PROVIDER=local)." -ForegroundColor Green
}

Write-Host "`nSetup complete. Ensure data/raw/ (9 files) and data/processed/nightowl.duckdb are restored per PORTABLE_SETUP.md." -ForegroundColor Green
