@echo off
setlocal
cd /d "%~dp0.."
set "PATH=D:\Codex\DockerDesktop\resources\bin;%ProgramFiles%\Docker\Docker\resources\bin;%PATH%"
where docker >nul 2>nul
if errorlevel 1 (
  echo Docker Desktop is not installed. Install and start it first.
  pause
  exit /b 1
)
docker info >nul 2>nul
if errorlevel 1 (
  echo Start Docker Desktop and wait for Engine running, then retry.
  pause
  exit /b 1
)
if not exist .env (
  echo Create .env using .env.example as described in README.md.
  pause
  exit /b 1
)
docker compose -f docker-compose.production.yml pull
if errorlevel 1 goto failed
docker compose -f docker-compose.production.yml up --wait --wait-timeout 240
if errorlevel 1 goto failed
echo Kittygram is running at http://localhost:9000/
start "" "http://localhost:9000/"
pause
exit /b 0
:failed
echo Startup failed. Read the error above. No data has been deleted.
pause
exit /b 1
