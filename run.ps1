# Quick launch of Beaver Habit Tracker (single-user local mode, no login).
# Usage:
#   .\run.ps1          -> start on http://127.0.0.1:9001 (LAN: http://<your-ip>:9001)
#   .\run.ps1 dev      -> with auto-reload on code changes
#   .\run.ps1 stop     -> stop the running server

param([string]$Mode = "")

$ErrorActionPreference = "Stop"
Set-Location -Path (Split-Path -Parent $MyInvocation.MyCommand.Path)

$Port = 9001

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

# Single-user local mode: no login, data persists in .user/habits.db.
$env:LOCAL_MODE = "true"

$args = @("run", "uvicorn", "beaverhabits.main:app", "--host", "0.0.0.0", "--port", "$Port")
if ($Mode -eq "dev") { $args += "--reload" }

Write-Host "Starting Beaver Habit Tracker on http://127.0.0.1:$Port ..."
$lanIps = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" -and $_.PrefixOrigin -ne "WellKnown" } |
    Select-Object -ExpandProperty IPAddress -Unique
foreach ($ip in $lanIps) { Write-Host "LAN access: http://${ip}:$Port" }
Write-Host "Press Ctrl+C to stop."
& uv @args
