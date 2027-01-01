@echo off
chcp 65001 >nul
title XXLORIX STORE BOT
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" bot.py
) else (
    echo Kutubxona o'rnatilmoqda...
    py -m pip install -r requirements.txt
    py bot.py
)
pause
