# ═══════════════════════════════════════════════════════════════
#  ESAB Product Care Agent — Graceful Stop Script
#  Run from the project root:  .\stop.ps1
# ═══════════════════════════════════════════════════════════════

Write-Host "⏹️  Stopping Product Care Agent..." -ForegroundColor Yellow

# Find and kill uvicorn processes
$procs = Get-Process -Name "python" -ErrorAction SilentlyContinue | Where-Object {
    $_.CommandLine -like "*uvicorn*" -or $_.MainWindowTitle -like "*uvicorn*"
}

if ($procs) {
    $procs | Stop-Process -Force
    Write-Host "✅  Server stopped." -ForegroundColor Green
} else {
    # Fallback: kill by port
    $netstat = netstat -ano | Select-String ":8000"
    if ($netstat) {
        $pids = $netstat | ForEach-Object { ($_ -split '\s+')[-1] } | Sort-Object -Unique
        foreach ($pid in $pids) {
            if ($pid -match '^\d+$') {
                Stop-Process -Id $pid -Force -ErrorAction SilentlyContinue
                Write-Host "✅  Killed PID $pid (port 8000)." -ForegroundColor Green
            }
        }
    } else {
        Write-Host "ℹ️   No running server found on port 8000." -ForegroundColor DarkGray
    }
}

# Clean up any background jobs from start.ps1
Get-Job | Remove-Job -Force -ErrorAction SilentlyContinue
Write-Host "✅  Done." -ForegroundColor Green
