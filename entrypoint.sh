#!/bin/bash
# ============================================================
# DOCKER ENTRYPOINT - Sets up cron for daily 2 AM UTC runs
# ============================================================

set -e

echo "🐳 Starting Daily Automation Container"
echo "Timezone: ${TZ:-UTC}"
echo "Current time: $(date)"

# Create cron job for daily 2 AM UTC
# Format: minute hour day month weekday command
CRON_SCHEDULE="0 2 * * *"
CRON_CMD="cd /app && python daily_automation.py >> /app/daily_content/automation.log 2>&1"

# Write crontab
echo "${CRON_SCHEDULE} ${CRON_CMD}" > /etc/cron.d/daily-automation
chmod 0644 /etc/cron.d/daily-automation
crontab /etc/cron.d/daily-automation

echo "⏰ Cron scheduled: ${CRON_SCHEDULE} (2:00 AM UTC daily)"
echo "📝 Logs: /app/daily_content/automation.log"

# Also run once immediately on startup (optional - comment out if not wanted)
echo "🚀 Running initial automation..."
python daily_automation.py

# Start cron in foreground
echo "✅ Starting cron daemon..."
exec cron -f