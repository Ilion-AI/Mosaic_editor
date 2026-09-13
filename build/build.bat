@echo off
rem =====================================================================
rem  Mosaic Editor -- Windows build script (ТЗ 8.5)
rem  Produces a portable folder: build\_out\MosaicEditor\MosaicEditor.exe
rem
rem  Requirements:
rem    * Windows 10/11 x64
rem    * Python 3.11+ on PATH (https://www.python.org/downloads/)
rem
rem  Usage: double-click this file or run it from cmd.
rem =====================================================================
setlocal enabledelayedexpansion

set ROOT=%~dp0..
set OUT=%~dp0_out
set WORK=%~dp0_work

echo ============================================================
echo  Mosaic Editor build
echo ============================================================

rem --- 1. Prepare a clean virtual environment --------------------------
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found on PATH. Install Python 3.11+ and retry.
    pause & exit /b 1
)

if exist "%WORK%\.venv" rmdir /s /q "%WORK%\.venv"
echo [1/5] Creating build virtualenv...
python -m venv "%WORK%\.venv"
call "%WORK%\.venv\Scripts\activate.bat"

echo [2/5] Installing dependencies...
python -m pip install --upgrade pip >nul
pip install PyQt6 numpy pillow pyinstaller || goto :error

rem --- 2. Clean previous output -----------------------------------------
echo [3/5] Cleaning previous build...
if exist "%OUT%" rmdir /s /q "%OUT%"
if exist "%ROOT%\build" rmdir /s /q "%ROOT%\build_temp" 2>nul

rem --- 3. Run PyInstaller -----------------------------------------------
echo [4/5] Running PyInstaller...
cd /d "%ROOT%"
pyinstaller --clean --noconfirm --distpath "%OUT%" --workpath "%WORK%\pyi" ^
    build\mosaic_editor.spec || goto :error

rem --- 4. Sanity check ----------------------------------------------------
echo [5/5] Verifying output...
if not exist "%OUT%\MosaicEditor\MosaicEditor.exe" goto :error
if not exist "%OUT%\MosaicEditor\mosaic_editor\resources\icon.ico" (
    echo [WARN] icon.ico is missing from the bundle resources
)

rem --- 5. Zip the distribution (optional, via PowerShell) ----------------
powershell -NoProfile -Command "Compress-Archive -Path '%OUT%\MosaicEditor\*' -DestinationPath '%OUT%\MosaicEditor-portable.zip' -Force" >nul 2>&1

echo.
echo ============================================================
echo  BUILD OK
echo  Application: %OUT%\MosaicEditor\MosaicEditor.exe
echo  Portable ZIP: %OUT%\MosaicEditor-portable.zip
echo ============================================================
call :deactivate 2>nul
pause
exit /b 0

:error
echo.
echo [ERROR] Build failed. See messages above.
call :deactivate 2>nul
pause
exit /b 1
