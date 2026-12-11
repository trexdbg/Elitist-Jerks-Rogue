@echo off
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
    py -3 web_app.py
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python 3 introuvable. Installez Python depuis python.org puis relancez.
    ) else (
        python web_app.py
    )
)
pause
