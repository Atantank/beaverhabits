@echo off
setlocal

rem Quick launch of Beaver Habit Tracker (local dev server, no login).
rem Usage:
rem   run.bat          -> start server on http://127.0.0.1:9001 and open browser
rem   run.bat dev      -> same, with auto-reload on code changes
rem   run.bat stop     -> stop the running server

cd /d "%~dp0"

set "PORT=9001"

if /i "%~1"=="stop" goto :stop

rem Find uv (PATH or user-level install)
where uv >nul 2>nul || set "PATH=%USERPROFILE%\.local\bin;%PATH%"

set "RELOAD="
if /i "%~1"=="dev" set "RELOAD=--reload"

rem Create local data dir if missing
if not exist ".user" mkdir ".user"

rem Single-user local mode: no login, data persists in .user\habits.db
set "LOCAL_MODE=true"

echo Starting Beaver Habit Tracker on http://127.0.0.1:%PORT% ...
echo LAN access: http://YOUR-IP:%PORT% (find it with ipconfig)
echo Press Ctrl+C to stop.
echo.

rem Open the browser after a short delay (server needs a few seconds)
start "" /min cmd /c "timeout /t 6 /nobreak >nul & start http://127.0.0.1:%PORT%/"

uv run uvicorn beaverhabits.main:app --host 0.0.0.0 --port %PORT% %RELOAD%
goto :eof

:stop
echo Stopping server on port %PORT%...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":%PORT% " ^| findstr LISTENING') do taskkill /F /PID %%a >nul 2>nul
echo Done.
goto :eof
