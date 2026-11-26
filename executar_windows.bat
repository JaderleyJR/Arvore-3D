@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
    py main.py
) else (
    python main.py
)
if errorlevel 1 (
    echo.
    echo Se faltam bibliotecas, execute instalar_windows.bat primeiro.
    pause
)
