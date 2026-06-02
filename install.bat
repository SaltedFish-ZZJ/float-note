@echo off
chcp 437 > nul
title FloatNote Installer
echo Starting installer...
python installer.py
if %errorlevel% neq 0 (
    echo.
    echo Python not found on this system.
    echo Please install Python 3.8+ from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH"
    echo.
    echo Or use the full installer package that includes Python.
    pause
)
