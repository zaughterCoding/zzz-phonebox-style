@echo off
rem ZZZ PhoneBox theme: build, start the bridge and open the launcher. Extra options go to bridge.py (e.g. --mock).
chcp 65001 >nul
cd /d "%~dp0"
set "PY=python"
where py >nul 2>nul
if not errorlevel 1 set "PY=py -3"
%PY% scripts\start.py %*
if errorlevel 1 pause
