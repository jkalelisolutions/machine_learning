@echo off
setlocal

rem Run from this file's directory so the script can find its local configuration.
cd /d "%~dp0"
if errorlevel 1 exit /b 1

set "SALES_DATA_DIR=%USERPROFILE%\Documents\Sales"
if not exist "%SALES_DATA_DIR%" mkdir "%SALES_DATA_DIR%"
if errorlevel 1 exit /b 1

py -3 "24_exercise.py"
exit /b %ERRORLEVEL%