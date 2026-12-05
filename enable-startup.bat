@echo off
setlocal
set "APP_DIR=%~dp0"
set "TASK_NAME=NEXORA EARN"
set "ACTION=cmd.exe /c ""%APP_DIR%start.bat"""
schtasks /Create /SC ONLOGON /TN "%TASK_NAME%" /TR "%ACTION%" /F
if errorlevel 1 (
  echo Could not register the startup task.
  exit /b 1
)
echo NEXORA EARN will launch when this Windows account signs in.
pause
