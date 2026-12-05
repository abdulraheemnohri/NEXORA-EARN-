@echo off
cd /d "%~dp0"
start "NEXORA EARN Server" /min py app.py
timeout /t 2 >nul
start "" http://127.0.0.1:8765
