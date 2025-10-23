import os
import subprocess
import sys

def install_requirements():
    """Install required packages for the scheduler"""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "schedule"])
        print("✓ Installed schedule package")
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install schedule package: {e}")
        return False
    return True

def create_logs_directory():
    """Create logs directory"""
    logs_dir = "logs"
    if not os.path.exists(logs_dir):
        os.makedirs(logs_dir)
        print(f"✓ Created logs directory: {logs_dir}")
    else:
        print(f"✓ Logs directory already exists: {logs_dir}")

def setup_windows_task():
    """Instructions for setting up Windows Task Scheduler"""
    print("\n" + "="*60)
    print("WINDOWS TASK SCHEDULER SETUP")
    print("="*60)
    print("To set up automatic execution every 2 hours:")
    print("1. Open Task Scheduler (taskschd.msc)")
    print("2. Click 'Create Basic Task'")
    print("3. Name: 'Noticeboard Auto Pokfruito'")
    print("4. Trigger: 'Daily'")
    print("5. Start time: Set to current time")
    print("6. Recur every: 1 days")
    print("7. Action: 'Start a program'")
    print(f"8. Program: {os.path.abspath('run_auto_pokfruito.bat')}")
    print("9. Advanced settings:")
    print("   - Check 'Repeat task every: 2 hours'")
    print("   - Check 'Stop at end of repetition duration'")
    print("   - Duration: 1 day")
    print("\nAlternatively, run the Python scheduler:")
    print(f"python {os.path.abspath('auto_pokfruito_scheduler.py')}")

def setup_linux_cron():
    """Instructions for setting up Linux cron job"""
    print("\n" + "="*60)
    print("LINUX CRON JOB SETUP")
    print("="*60)
    print("To set up automatic execution every 2 hours:")
    print("1. Open crontab: crontab -e")
    print("2. Add this line:")
    print(f"   0 */2 * * * {os.path.abspath('run_auto_pokfruito.sh')}")
    print("\nAlternatively, run the Python scheduler:")
    print(f"python3 {os.path.abspath('auto_pokfruito_scheduler.py')}")

def test_command():
    """Test the auto_pokfruito command"""
    print("\n" + "="*60)
    print("TESTING AUTO POKFRUITO COMMAND")
    print("="*60)
    try:
        result = subprocess.run([
            sys.executable, "manage.py", "auto_pokfruito", "--dry-run", "--pokfruito-per-run=5"
        ], capture_output=True, text=True, timeout=60)
        
        if result.returncode == 0:
            print("✓ Auto pokfruito command test successful!")
            print("Output:")
            print(result.stdout)
        else:
            print("✗ Auto pokfruito command test failed!")
            print("Error:")
            print(result.stderr)
    except subprocess.TimeoutExpired:
        print("✗ Auto pokfruito command test timed out")
    except Exception as e:
        print(f"✗ Error testing auto pokfruito command: {e}")

def main():
    """Main setup function"""
    print("Noticeboard Auto Pokfruito Setup")
    print("="*40)
    
    # Install requirements
    if not install_requirements():
        print("Setup failed: Could not install requirements")
        return
    
    # Create logs directory
    create_logs_directory()
    
    # Test the command
    test_command()
    
    # Platform-specific setup instructions
    if os.name == 'nt':  # Windows
        setup_windows_task()
    else:  # Linux/Unix
        setup_linux_cron()
    
    print("\n" + "="*60)
    print("SETUP COMPLETE!")
    print("="*60)
    print("The automated pokfruito system is ready to use.")
    print("You can manually run it with:")
    print("python manage.py auto_pokfruito")

if __name__ == "__main__":
    main()
