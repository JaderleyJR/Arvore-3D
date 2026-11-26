@echo off
setlocal
cd /d "%~dp0"
echo Instalando dependencias do TP1 CCO 2D/3D...
where py >nul 2>nul
if not errorlevel 1 (
    py -m pip install -r requirements.txt
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo ERRO: Python nao encontrado. Instale em https://www.python.org/downloads/windows/
        pause
        exit /b 1
    )
    python -m pip install -r requirements.txt
)
if errorlevel 1 (
    echo Houve um erro ao instalar as bibliotecas.
    pause
    exit /b 1
)
echo Bibliotecas instaladas. Execute executar_windows.bat.
pause
