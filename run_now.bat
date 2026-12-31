@echo off
REM ============================================================
REM RUN DAILY AUTOMATION MANUALLY RIGHT NOW
REM ============================================================

set SCRIPT_DIR=%~dp0
set PYTHON_EXE=C:\Users\jampy\AppData\Roaming\Python\Python313\python.exe
set MAIN_SCRIPT=%SCRIPT_DIR%daily_automation.py

echo.
echo ============================================================
echo  RUNNING DAILY AUTOMATION NOW
echo ============================================================
echo.

"%PYTHON_EXE%" "%MAIN_SCRIPT%"

echo.
echo Done. Check logs in daily_content\automation.log
pause