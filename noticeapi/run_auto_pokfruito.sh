#!/bin/bash
# Automated Pokfruito Scheduler for Noticeboard API
# This script runs the auto_pokfruito management command every 2 hours

PROJECT_DIR="/path/to/your/noticeapi"
PYTHON_PATH="python3"
LOG_FILE="$PROJECT_DIR/logs/auto_pokfruito.log"

# Create logs directory if it doesn't exist
mkdir -p "$PROJECT_DIR/logs"

# Change to project directory
cd "$PROJECT_DIR"

# Run the auto pokfruito command
echo "[$(date)] Starting automated pokfruito process" >> "$LOG_FILE"
"$PYTHON_PATH" manage.py auto_pokfruito --pokfruito-per-run=10 >> "$LOG_FILE" 2>&1
echo "[$(date)] Automated pokfruito process completed" >> "$LOG_FILE"
echo "" >> "$LOG_FILE"
