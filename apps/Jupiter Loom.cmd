@echo off
cd /d "%~dp0"
python -B jupiter_loom.py %*
if errorlevel 1 pause
