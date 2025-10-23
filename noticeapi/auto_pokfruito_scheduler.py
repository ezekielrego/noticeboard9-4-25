import schedule
import time
import subprocess
import os
import logging
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/auto_pokfruito_scheduler.log'),
        logging.StreamHandler()
    ]
)

def run_auto_pokfruito():
    """Run the auto_pokfruito management command"""
    try:
        # Change to project directory
        project_dir = os.path.dirname(os.path.abspath(__file__))
        os.chdir(project_dir)
        
        # Run the command
        result = subprocess.run([
            'python', 'manage.py', 'auto_pokfruito', '--pokfruito-per-run=10'
        ], capture_output=True, text=True, timeout=300)  # 5 minute timeout
        
        if result.returncode == 0:
            logging.info("Auto pokfruito command completed successfully")
            logging.info(f"Output: {result.stdout}")
        else:
            logging.error(f"Auto pokfruito command failed with return code {result.returncode}")
            logging.error(f"Error: {result.stderr}")
            
    except subprocess.TimeoutExpired:
        logging.error("Auto pokfruito command timed out")
    except Exception as e:
        logging.error(f"Error running auto pokfruito command: {e}")

def main():
    """Main scheduler function"""
    logging.info("Starting automated pokfruito scheduler")
    
    # Schedule the job to run every 2 hours
    schedule.every(2).hours.do(run_auto_pokfruito)
    
    # Run once immediately for testing
    logging.info("Running initial auto pokfruito command")
    run_auto_pokfruito()
    
    # Keep the scheduler running
    while True:
        schedule.run_pending()
        time.sleep(60)  # Check every minute

if __name__ == "__main__":
    main()
