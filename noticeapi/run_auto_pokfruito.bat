@echo off
REM Automated Pokfruito Scheduler for Noticeboard API
REM This script runs the auto_pokfruito management command every 2 hours

set PROJECT_DIR=C:\Users\Ezekiel\Desktop\freshnotice\noticeapi
set PYTHON_PATH=python
set LOG_FILE=%PROJECT_DIR%\logs\auto_pokfruito.log

REM Create logs directory if it doesn't exist
if not exist "%PROJECT_DIR%\logs" mkdir "%PROJECT_DIR%\logs"

REM Change to project directory
cd /d "%PROJECT_DIR%"

REM Run the auto pokfruito command
echo [%date% %time%] Starting automated pokfruito process >> "%LOG_FILE%"
"%PYTHON_PATH%" manage.py auto_pokfruito --pokfruito-per-run=10 >> "%LOG_FILE%" 2>&1
echo [%date% %time%] Automated pokfruito process completed >> "%LOG_FILE%"
echo. >> "%LOG_FILE%"
