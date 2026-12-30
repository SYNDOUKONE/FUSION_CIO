@echo off
setlocal
cd /d "%~dp0runtime"
"%~dp0runtime\python.exe" "%~dp0runtime\launcher.py"
if errorlevel 1 pause
endlocal
