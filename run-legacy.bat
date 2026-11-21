@echo off
cd /d "%~dp0"
if exist ".runtime\python\python.exe" (
  ".runtime\python\python.exe" -m autonomous_world %*
) else (
  python -m autonomous_world %*
)
pause
