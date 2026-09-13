@echo off
rem =====================================================================
rem  Mosaic Editor -- запуск из исходников на Windows (без сборки exe)
rem
rem  Требуется Python 3.11+ (https://www.python.org/downloads/),
rem  при установке отметьте "Add python.exe to PATH".
rem
rem  Первый запуск: создаёт .venv-run и ставит зависимости.
rem  Последующие запуски: мгновенный старт.
rem =====================================================================
setlocal
set ROOT=%~dp0
set VENV=%ROOT%.venv-run

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python не найден. Установите Python 3.11+ с python.org
    echo и отметьте "Add python.exe to PATH" при установке.
    pause & exit /b 1
)

if not exist "%VENV%\Scripts\python.exe" (
    echo [1/3] Создание виртуального окружения...
    python -m venv "%VENV%" || goto :error
    echo [2/3] Установка зависимостей: PyQt6, numpy, pillow...
    "%VENV%\Scripts\python.exe" -m pip install --upgrade pip >nul
    "%VENV%\Scripts\python.exe" -m pip install -r "%ROOT%requirements.txt" || goto :error
)

echo [3/3] Запуск Mosaic Editor...
"%VENV%\Scripts\python.exe" "%ROOT%run.py" %*
exit /b 0

:error
echo.
echo [ERROR] Запуск не удался, см. сообщения выше.
pause
exit /b 1
