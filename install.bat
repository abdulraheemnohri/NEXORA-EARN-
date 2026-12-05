@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (echo Python 3.11+ is required. Install from https://www.python.org/downloads/ & pause & exit /b 1)
py -c "import sys; assert sys.version_info >= (3,11), 'Python 3.11+ required'"
if errorlevel 1 (echo Please install Python 3.11 or newer. & pause & exit /b 1)
if not exist data mkdir data
echo NEXORA EARN local setup complete. No third-party packages required.
pause
