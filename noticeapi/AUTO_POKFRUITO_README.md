# Automated Pokfruito System for Noticeboard API

This system automatically adds pokfruito to listings in your Noticeboard API with a priority-based system.

## Features

- **Priority System**: Sponsored listings get priority, followed by new listings, then others
- **Configurable**: Adjust the number of pokfruito per run
- **Safe**: Dry-run mode to test without making changes
- **Scheduled**: Can run automatically every 2 hours
- **Logging**: Comprehensive logging for monitoring
- **Manual Likes Integration**: Increments the `manual_likes` field in the listings table

## Priority Distribution

- **60%** of pokfruito go to sponsored listings (PremiumListing)
- **30%** of pokfruito go to new listings (created in last 7 days)
- **10%** of pokfruito go to other listings

## Installation

1. **Run the setup script**:
   ```bash
   python setup_auto_pokfruito.py
   ```

2. **Test the system**:
   ```bash
   python manage.py auto_pokfruito --dry-run --pokfruito-per-run=5
   ```

## Usage

### Manual Execution

```bash
# Run with default settings (10 pokfruito)
python manage.py auto_pokfruito

# Run with custom number of pokfruito
python manage.py auto_pokfruito --pokfruito-per-run=15

# Dry run (test without making changes)
python manage.py auto_pokfruito --dry-run
```

### Automated Scheduling

#### Option 1: Python Scheduler (Recommended)
```bash
python auto_pokfruito_scheduler.py
```

#### Option 2: Windows Task Scheduler
1. Open Task Scheduler (`taskschd.msc`)
2. Create Basic Task: "Noticeboard Auto Pokfruito"
3. Set trigger to run every 2 hours
4. Action: Run `run_auto_pokfruito.bat`

#### Option 3: Linux Cron Job
```bash
# Edit crontab
crontab -e

# Add this line to run every 2 hours
0 */2 * * * /path/to/your/noticeapi/run_auto_pokfruito.sh
```

## Files Created

- `noticeapp/management/commands/auto_pokfruito.py` - Main management command
- `auto_pokfruito_scheduler.py` - Python-based scheduler
- `run_auto_pokfruito.bat` - Windows batch file
- `run_auto_pokfruito.sh` - Linux shell script
- `setup_auto_pokfruito.py` - Setup and test script

## Manual Likes Integration

The system increments the `manual_likes` field in the `listings` table directly. This means:
- No additional database records are created
- The pokfruito count is added to the existing like count
- Total likes = user likes + manual_likes (pokfruito)

## Monitoring

- Logs are written to `logs/auto_pokfruito.log`
- Scheduler logs go to `logs/auto_pokfruito_scheduler.log`
- Check Django admin for listing manual_likes counts

## Configuration

You can modify the priority distribution in `auto_pokfruito.py`:

```python
# Current distribution
sponsored_count = int(pokfruito_per_run * 0.6)  # 60%
new_count = int(pokfruito_per_run * 0.3)         # 30%
other_count = pokfruito_per_run - sponsored_count - new_count  # 10%
```

## cPanel Compatibility

This system is designed to work with cPanel hosting:
- Uses standard Django management commands
- Compatible with cPanel cron jobs
- No special server requirements
- Can be run via cPanel's "Cron Jobs" feature

### cPanel Setup
1. Go to cPanel → Cron Jobs
2. Add new cron job:
   - **Minute**: 0
   - **Hour**: */2 (every 2 hours)
   - **Day**: *
   - **Month**: *
   - **Weekday**: *
   - **Command**: `/usr/bin/python3 /path/to/your/noticeapi/manage.py auto_pokfruito --pokfruito-per-run=10`

## Troubleshooting

1. **No listings found**: Make sure you have listings in your database
2. **Permission errors**: Ensure the script has write access to the logs directory
3. **Database errors**: Check your Django database configuration
4. **Scheduler not running**: Verify the scheduler process is active

## Testing

Always test with `--dry-run` first:
```bash
python manage.py auto_pokfruito --dry-run --pokfruito-per-run=5
```

This will show you what would happen without actually adding pokfruito.
