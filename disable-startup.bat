@echo off
setlocal
schtasks /Delete /TN "NEXORA EARN" /F
if errorlevel 1 (
  echo Startup task was not found or could not be removed.
  exit /b 1
)
echo NEXORA EARN startup task removed.
pause
