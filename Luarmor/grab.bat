@echo off
python "%~dp0grab.py" %*
if errorlevel 1 pause
