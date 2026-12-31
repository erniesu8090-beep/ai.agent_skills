@echo off
rem Launch Gemini App selective skill packager (ASCII only, CRLF).
setlocal
cd /d "%~dp0"

set "PY_CMD="
python --version >nul 2>&1 && set "PY_CMD=python"
if not defined PY_CMD (
    py -3.13 --version >nul 2>&1 && set "PY_CMD=py -3.13"
)

if not defined PY_CMD (
    echo [ERROR] Python not found. Please install Python 3.13.
    pause
    exit /b 1
)

%PY_CMD% "%~dp0scripts\pack4gemini.py" %*
if errorlevel 1 (
    echo.
    echo [ERROR] scripts\pack4gemini.py exited with an error.
    pause
    exit /b 1
)
exit /b 0
