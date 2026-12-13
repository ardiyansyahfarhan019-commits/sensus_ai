@echo off
setlocal
echo Memulai SensusAI. Tunggu hingga browser terbuka ...
cd /d "%~dp0"
".venv\Scripts\python.exe" -B -u jalankan.py --browser
if errorlevel 1 pause
