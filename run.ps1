# Quick launch of Beaver Habit Tracker (local dev server, no login).
# Usage:
#   .\run.ps1          -> start on http://127.0.0.1:9001
#   .\run.ps1 dev      -> with auto-reload on code changes
#   .\run.ps1 stop     -> stop the running server

param([string]$Mode = "")

$ErrorActionPreference = "Stop"
Set-Location -Path (Split-Path -Parent $MyInvocation.MyCommand.Path)

$Port  = 9001
$Email = "local@example.com"

# Make sure uv is on PATH for this session
$env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")
$env:Path = "$env:USERPROFILE\.local\bin;$env:Path"

if ($Mode -eq "stop") {
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($conn) { Stop-Process -Id $conn.OwningProcess -Force; Write-Host "Stopped (PID $($conn.OwningProcess))." }
    else { Write-Host "Server is not running on port $Port." }
    return
}

# Ensure data dir exists
New-Item -ItemType Directory -Force -Path ".user" | Out-Null

$env:TRUSTED_LOCAL_EMAIL = $Email

$args = @("run", "uvicorn", "beaverhabits.main:app", "--host", "127.0.0.1", "--port", "$Port")
if ($Mode -eq "dev") { $args += "--reload" }

Write-Host "Starting Beaver Habit Tracker on http://127.0.0.1:$Port ..."
Write-Host "Press Ctrl+C to stop."
& uv @args
