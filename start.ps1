# ═══════════════════════════════════════════════════════════════
#  ESAB Product Care Agent — One-Click Startup Script
#  Run from the project root:  .\start.ps1
# ═══════════════════════════════════════════════════════════════

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

Write-Host ""
Write-Host "╔══════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   ESAB Product Care Agent  —  v2.0 Pilot        ║" -ForegroundColor Cyan
Write-Host "╚══════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# ── 1. Check Python ──────────────────────────────────────────────────────────
try {
    $pyVer = python --version 2>&1
    Write-Host "✅  Python: $pyVer" -ForegroundColor Green
} catch {
    Write-Host "❌  Python not found. Please install Python 3.10+." -ForegroundColor Red
    exit 1
}

# ── 2. Activate virtual environment if present ───────────────────────────────
if (Test-Path ".venv\Scripts\Activate.ps1") {
    Write-Host "✅  Activating virtual environment..." -ForegroundColor Green
    & ".venv\Scripts\Activate.ps1"
} elseif (Test-Path "venv\Scripts\Activate.ps1") {
    Write-Host "✅  Activating virtual environment..." -ForegroundColor Green
    & "venv\Scripts\Activate.ps1"
} else {
    Write-Host "⚠️   No virtual environment found — using system Python." -ForegroundColor Yellow
}

# ── 3. Install / verify dependencies ─────────────────────────────────────────
Write-Host "📦  Checking dependencies..." -ForegroundColor Cyan
pip install -q -r requirements.txt
Write-Host "✅  Dependencies ready." -ForegroundColor Green

# ── 4. Create .env from example if missing ───────────────────────────────────
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "⚠️   Created .env from .env.example — review settings before production use." -ForegroundColor Yellow
}

# ── 5. Check LM Studio reachability ──────────────────────────────────────────
Write-Host "🔍  Checking LM Studio..." -ForegroundColor Cyan
try {
    $response = Invoke-WebRequest -Uri "http://localhost:1234/v1/models" -TimeoutSec 5 -UseBasicParsing -ErrorAction Stop
    Write-Host "✅  LM Studio is reachable." -ForegroundColor Green
} catch {
    Write-Host "⚠️   LM Studio not reachable at http://localhost:1234 — AI responses will be unavailable." -ForegroundColor Yellow
    Write-Host "    Start LM Studio and load a model to enable AI features." -ForegroundColor Yellow
}

# ── 6. Ensure data directories exist ─────────────────────────────────────────
New-Item -ItemType Directory -Force -Path "data\db" | Out-Null
New-Item -ItemType Directory -Force -Path "data\knowledge" | Out-Null
New-Item -ItemType Directory -Force -Path "backend\uploads" | Out-Null
Write-Host "✅  Data directories ready." -ForegroundColor Green

# ── 7. Launch server ─────────────────────────────────────────────────────────
$port = 8000
$url  = "http://localhost:$port"

Write-Host ""
Write-Host "🚀  Starting server on $url ..." -ForegroundColor Cyan
Write-Host "    Press Ctrl+C to stop." -ForegroundColor DarkGray
Write-Host ""

# Open browser after a short delay (background job)
Start-Job -ScriptBlock {
    param($u)
    Start-Sleep -Seconds 4
    Start-Process $u
} -ArgumentList $url | Out-Null

# Run uvicorn (blocking)
python -m uvicorn backend.main:app --host 127.0.0.1 --port $port --reload
