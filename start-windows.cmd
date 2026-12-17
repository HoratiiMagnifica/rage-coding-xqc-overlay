@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto usepython
py -3 desktop_mascot.py
goto done
:usepython
python desktop_mascot.py
:done
if errorlevel 1 pause
