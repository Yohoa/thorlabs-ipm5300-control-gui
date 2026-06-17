@echo off
cd /d "%~dp0"
py -B thorlabs_ipm_web.py --bind 127.0.0.1 --http-port 8765
pause
