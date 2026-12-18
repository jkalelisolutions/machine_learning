@echo off
setlocal

cd /d "%~dp0"
if errorlevel 1 (
    echo ERROR: Could not open the generator folder.
    pause
    exit /b 1
)

if not exist "config.env" (
    echo ERROR: config.env was not found beside GENERATOR.bat.
    echo Create config.env with the required settings, then try again.
    pause
    exit /b 1
)

set "SALES_DATA_DIR=%USERPROFILE%\Documents\Sales"
if not exist "%SALES_DATA_DIR%" (
    mkdir "%SALES_DATA_DIR%"
    if errorlevel 1 (
        echo ERROR: Could not create "%SALES_DATA_DIR%".
        pause
        exit /b 1
    )
)

echo Sales data folder: "%SALES_DATA_DIR%"
echo Starting the sales generator. Keep this window open.
echo Log file: "%SALES_DATA_DIR%\Sales.log"
echo Stop the generator with Ctrl+C.
echo.

py -3 "Day24_exercise.py"
set "EXIT_CODE=%ERRORLEVEL%"
if not "%EXIT_CODE%"=="0" (
    echo.
    echo ERROR: The generator stopped with exit code %EXIT_CODE%.
    echo Check the error above and the log file shown earlier.
)
pause
exit /b %EXIT_CODE%