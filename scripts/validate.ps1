# NightOwl Intelligence — Full Validation Script (Backend, Frontend Typecheck/Tests/Build)
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

Write-Host "1/4 Running backend Pytest suite..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m pytest tests -v

Write-Host "`n2/4 Running frontend TypeScript check..." -ForegroundColor Cyan
Push-Location frontend
npm run typecheck

Write-Host "`n3/4 Running frontend Vitest suite..." -ForegroundColor Cyan
npm test

Write-Host "`n4/4 Running frontend production build..." -ForegroundColor Cyan
npm run build
Pop-Location

Write-Host "`nAll validation checks completed successfully." -ForegroundColor Green
