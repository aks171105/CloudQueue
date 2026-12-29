@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Follow the Windows setup in README.md to prepare Python.
  pause
  exit /b 1
)
docker info >nul 2>&1
if errorlevel 1 (
  echo Open Docker Desktop and wait for the engine. Then run this file again.
  echo For a recorded example open docs\local-demo.txt
  pause
  exit /b 1
)
".venv\Scripts\python.exe" scripts\demo.py
if errorlevel 1 (
  echo Check Docker Desktop and the troubleshooting section in docs\interviewer-demo.md.
  pause
  exit /b 1
)
echo.
echo You can leave the demo running for questions. Use docker compose stop when done.
pause
