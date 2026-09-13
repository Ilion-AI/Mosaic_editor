@echo off
rem =====================================================================
rem  Mosaic Editor -- autonomous GUI test matrix on Windows.
rem  Results: qa\logs\*.jsonl + qa\logs\report.md + qa\logs\summary.json
rem  Usage: double-click, or: qa\run_matrix.bat [smoke|quick|full]
rem =====================================================================
setlocal
set PROFILE=%1
if "%PROFILE%"=="" set PROFILE=quick

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.11+ and add to PATH.
    pause & exit /b 1
)

if not exist ".venv-run\Scripts\python.exe" (
    echo Creating test environment...
    python -m venv .venv-run || goto :err
    .venv-run\Scripts\python.exe -m pip install --upgrade pip >nul
    .venv-run\Scripts\python.exe -m pip install PyQt6 numpy pillow || goto :err
)

set QT_QPA_PLATFORM=offscreen
.venv-run\Scripts\python.exe -m pytest tests -q
.venv-run\Scripts\python.exe -m qa.run_matrix --profile %PROFILE%
set RC=%ERRORLEVEL%
echo.
echo Logs: %CD%\qa\logs
if %RC% NEQ 0 echo [!] Hard crashes detected -- see report.md
pause
exit /b %RC%
:err
echo [ERROR] Environment setup failed.
pause
exit /b 1
