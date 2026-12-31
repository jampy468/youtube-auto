@echo off
REM ============================================================
REM WINDOWS TASK SCHEDULER SETUP FOR DAILY AUTOMATION
REM Run this ONCE as Administrator to install the daily task
REM ============================================================

set SCRIPT_DIR=%~dp0
set PYTHON_EXE=C:\Users\jampy\AppData\Roaming\Python\Python313\python.exe
set MAIN_SCRIPT=%SCRIPT_DIR%daily_automation.py
set LOG_FILE=%SCRIPT_DIR%daily_content\automation.log

echo.
echo ============================================================
echo  DAILY AUTOMATION TASK SCHEDULER SETUP
echo ============================================================
echo.
echo This will create a Windows Task that runs daily at 2:00 AM
echo Python: %PYTHON_EXE%
echo Script: %MAIN_SCRIPT%
echo Logs:   %LOG_FILE%
echo.

REM Check if running as admin
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo ERROR: Please run this as ADMINISTRATOR
    echo Right-click Command Prompt -> "Run as administrator"
    pause
    exit /b 1
)

REM Create the task
echo Creating scheduled task...
schtasks /create /tn "DailyAIAutomation" ^
    /tr "\"%PYTHON_EXE%\" \"%MAIN_SCRIPT%\"" ^
    /sc daily /st 02:00 ^
    /rl HIGHEST ^
    /f

if %errorLevel% equ 0 (
    echo.
    echo ✅ Task created successfully!
    echo.
    echo The automation will run daily at 2:00 AM
    echo It will:
    echo   - Generate a new AI-themed video
    echo   - Create thumbnail and metadata
    echo   - Upload to YouTube (auto-scheduled)
    echo   - Prepare Instagram/Facebook captions
    echo.
    echo To view/edit the task: Open "Task Scheduler" -> "Task Scheduler Library"
    echo To run manually now: schtasks /run /tn "DailyAIAutomation"
    echo To see logs: type "%LOG_FILE%"
) else (
    echo.
    echo ❌ Failed to create task. Check permissions.
)

echo.
pause