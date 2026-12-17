@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>nul
if errorlevel 1 goto python
py.exe -3 "%~dp0desktop_mascot_windows.py" %*
goto end
:python
python.exe "%~dp0desktop_mascot_windows.py" %*
:end
set code=%errorlevel%
if not "%code%"=="0" pause
exit /b %code%
