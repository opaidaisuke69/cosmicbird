@echo off
setlocal
cd /d "%~dp0"

set "PYTHON_EXE="

:: 1. Prefer Python 3.12 where pygame & pymunk are installed
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" -c "import pygame, pymunk" >nul 2>&1
    if not errorlevel 1 set "PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
)

:: 2. Fallback: check python on PATH
if not defined PYTHON_EXE (
    python -c "import pygame, pymunk" >nul 2>&1
    if not errorlevel 1 set "PYTHON_EXE=python"
)

:: 3. Fallback: check py launcher
if not defined PYTHON_EXE (
    py -c "import pygame, pymunk" >nul 2>&1
    if not errorlevel 1 set "PYTHON_EXE=py"
)

if not defined PYTHON_EXE (
    echo.
    echo [ERROR] Could not find a Python installation with 'pygame' and 'pymunk'.
    echo Please install dependencies first:
    echo     pip install pygame pymunk
    echo.
    pause
    exit /b 1
)

echo Launching Cosmic Birds...
"%PYTHON_EXE%" "%~dp0main.py"
if errorlevel 1 (
    echo.
    echo The game exited with an error.
    pause
)
endlocal
