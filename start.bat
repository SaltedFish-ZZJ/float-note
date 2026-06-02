@echo off
chcp 437 > nul
cd /d "%~dp0"
start "" "C:\Users\win\AppData\Local\Programs\Python\Python313\pythonw.exe" main.py
