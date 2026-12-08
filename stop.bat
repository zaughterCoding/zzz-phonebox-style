@echo off
rem ZZZ PhoneBox theme: stop the background bridge started by start.bat.
chcp 65001 >nul
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"
%PY% scripts\start.py --stop %*
pause
