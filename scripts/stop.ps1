# NightOwl Intelligence - Safe Stop Script (stops only repo uvicorn/vite listeners on 8000/5173)
# Compatible with Windows PowerShell 5.1 and PowerShell 7+
$ErrorActionPreference = "Continue"

foreach ($port in @(8000, 5173)) {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    if (-not $conns) {
        Write-Host "No listener found on port $port."
        continue
    }
    foreach ($c in $conns) {
        $proc = Get-CimInstance Win32_Process -Filter "ProcessId = $($c.OwningProcess)" -ErrorAction SilentlyContinue
        if ($proc -and ($proc.CommandLine -match "uvicorn|api\.main|vite|nightowl")) {
            Write-Host "Stopping NightOwl process PID $($proc.ProcessId) on port $port..." -ForegroundColor Yellow
            Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue
        } else {
            Write-Warning "Skipping PID $($c.OwningProcess) on port $port (does not appear to be a NightOwl uvicorn/vite process)."
        }
    }
}
