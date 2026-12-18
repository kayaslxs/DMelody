@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if errorlevel 1 (
    echo Python Launcher bulunamadi. Python 3.11 veya daha yenisini kurun.
    pause
    exit /b 1
)

py -3.11 -m venv .venv
if errorlevel 1 (
    echo Python 3.11 sanal ortami olusturulamadi.
    pause
    exit /b 1
)

.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
    echo Paket kurulumu basarisiz.
    pause
    exit /b 1
)

echo.
echo Kurulum tamamlandi.
pause
