@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    echo Once install.bat dosyasini calistirin.
    pause
    exit /b 1
)
.venv\Scripts\python.exe main.py train %*
pause
