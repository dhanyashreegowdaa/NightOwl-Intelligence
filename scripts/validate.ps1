# NightOwl Intelligence - Full Validation Script (Backend, Frontend Typecheck/Tests/Build)
# Compatible with Windows PowerShell 5.1 and PowerShell 7+
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $RepoRoot

Write-Host "1/4 Running backend Pytest suite..." -ForegroundColor Cyan
& .\.venv\Scripts\python.exe -m pytest tests -v
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "`n2/4 Running frontend TypeScript check..." -ForegroundColor Cyan
Push-Location -LiteralPath "frontend"
try {
    npm run typecheck
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "`n3/4 Running frontend Vitest suite..." -ForegroundColor Cyan
    npm test
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "`n4/4 Running frontend production build..." -ForegroundColor Cyan
    npm run build
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    Pop-Location
}

Write-Host "`nAll validation checks completed successfully." -ForegroundColor Green
