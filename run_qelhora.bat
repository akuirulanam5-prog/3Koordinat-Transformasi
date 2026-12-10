@echo off
title QELHORA - Three Celestial Coordinate Systems. One Universe.
cd /d "%~dp0"
set QT_API=pyside6
set PYTHONPATH=%~dp0python_app
"%~dp0.venv-kbs310\Scripts\python.exe" "%~dp0python_app\kbs\main.py"
if errorlevel 1 (
    echo.
    echo [ERROR] QELHORA exited with code %errorlevel%.
    pause
)
