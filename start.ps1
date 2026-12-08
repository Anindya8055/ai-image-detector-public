#!/usr/bin/env pwsh
# One-command startup for AI Image Detector on Windows PowerShell.
# Creates/activates the Python venv, installs deps, initializes the DB,
# then runs the backend (uvicorn) and frontend (vite) concurrently.

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Set-Location $root

# --- Backend setup ---
if (-not (Test-Path "$root\venv")) {
    Write-Host "Creating Python virtual environment..." -ForegroundColor Cyan
    python -m venv venv
}

$venvPython = "$root\venv\Scripts\python.exe"

Write-Host "Installing backend dependencies..." -ForegroundColor Cyan
& $venvPython -m pip install --upgrade pip | Out-Null
& $venvPython -m pip install -r backend/requirements.txt

Write-Host "Initializing database..." -ForegroundColor Cyan
$env:PYTHONPATH = $root
& $venvPython -m backend.database.init_db

# --- Frontend setup ---
if (-not (Test-Path "$root\frontend\node_modules")) {
    Write-Host "Installing frontend dependencies..." -ForegroundColor Cyan
    Push-Location "$root\frontend"
    npm install
    Pop-Location
}

# --- Run both concurrently ---
Write-Host "Starting backend (http://127.0.0.1:8000) and frontend (http://127.0.0.1:5173)..." -ForegroundColor Green

$backendJob = Start-Process -FilePath $venvPython `
    -ArgumentList "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload" `
    -WorkingDirectory $root -PassThru -NoNewWindow

$npmCmd = (Get-Command npm.cmd -ErrorAction SilentlyContinue).Source
if (-not $npmCmd) { $npmCmd = (Get-Command npm -ErrorAction Stop).Source }

$frontendJob = Start-Process -FilePath $npmCmd `
    -ArgumentList "run", "dev" `
    -WorkingDirectory "$root\frontend" -PassThru -NoNewWindow

# Note: if you see "EACCES: permission denied" on port 5173 (seen on machines with
# Hyper-V/WSL2 reserved port ranges), run manually with an alternate port instead:
#   npx vite --host 127.0.0.1 --port 8080
# and set VITE_API_BASE_URL in frontend/.env if the backend isn't on the default 8000.

Write-Host "Backend PID: $($backendJob.Id)  Frontend PID: $($frontendJob.Id)"
Write-Host "Press Ctrl+C to stop both, or close this window."

try {
    Wait-Process -Id $backendJob.Id, $frontendJob.Id
} finally {
    Stop-Process -Id $backendJob.Id -ErrorAction SilentlyContinue
    Stop-Process -Id $frontendJob.Id -ErrorAction SilentlyContinue
}
