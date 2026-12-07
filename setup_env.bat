@echo off
chcp 437 >nul
echo ============================================================
echo   OCR Electronics Specs - Environment Setup
echo ============================================================
echo.

REM ── Check Python ──
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found in PATH!
    echo Please install Python 3.11 from: https://python.org/downloads
    echo Make sure to check "Add Python to PATH" during install.
    echo.
    pause
    exit /b 1
)

python --version
echo.

REM ── Check Python version >= 3.9 ──
python -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3.9 or higher is required!
    pause
    exit /b 1
)

REM ── Move to project root ──
cd /d "%~dp0"
echo [INFO] Project directory: %CD%
echo.

REM ── Remove old .venv if exists ──
if exist ".venv" (
    echo [INFO] Removing old .venv...
    rmdir /s /q .venv
)

REM ── Create virtual environment ──
echo [INFO] Creating virtual environment .venv...
python -m venv .venv
if errorlevel 1 (
    echo [ERROR] Failed to create virtual environment!
    pause
    exit /b 1
)
echo [OK] Virtual environment created.
echo.

REM ── Upgrade pip ──
echo [INFO] Upgrading pip...
.venv\Scripts\python.exe -m pip install --upgrade pip --quiet

REM ── Install packages ──
echo [INFO] Installing packages from requirements.txt...
echo        (First time may take 3-5 minutes)
echo.
.venv\Scripts\pip.exe install -r requirements.txt

if errorlevel 1 (
    echo.
    echo [ERROR] Package installation failed!
    echo Try manually:
    echo   .venv\Scripts\pip.exe install easyocr opencv-python matplotlib jiwer pandas tabulate
    echo.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   [SUCCESS] Environment is ready!
echo ============================================================
echo.
echo Next steps:
echo   1. Copy 30 images into: data\raw_images\
echo   2. Run: .venv\Scripts\python.exe src\prepare_data.py
echo   3. Fill in: data\ground_truth.csv
echo   4. Run: .venv\Scripts\python.exe src\run_easyocr.py
echo   5. Run: .venv\Scripts\python.exe src\evaluate.py
echo.
pause
