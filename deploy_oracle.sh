#!/bin/bash
# ============================================================
# ORACLE CLOUD FREE TIER - ONE-CLICK DEPLOY
# Runs on: VM.Standard.A1.Flex (4 OCPU, 24GB RAM, 200GB)
# ============================================================

set -e

echo "🚀 Deploying Daily Automation on Oracle Cloud Free Tier"

# Update system
sudo apt-get update && sudo apt-get upgrade -y

# Install Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER

# Install Docker Compose plugin
sudo apt-get install -y docker-compose-plugin git

# Clone repo (replace with your repo)
REPO_URL="https://github.com/YOUR_USERNAME/YOUR_REPO.git"
APP_DIR="$HOME/youtube-auto"

if [ ! -d "$APP_DIR" ]; then
    git clone "$REPO_URL" "$APP_DIR"
fi

cd "$APP_DIR/youtube-auto"

# Create directories
mkdir -p daily_content/videos daily_content/thumbnails daily_content/metadata daily_assets

# Prompt for credentials if not present
if [ ! -f youtube_credentials.json ]; then
    echo ""
    echo "📋 CREDENTIALS NEEDED"
    echo "Copy these files to $APP_DIR/youtube-auto/:"
    echo "  1. youtube_credentials.json (from Google Cloud Console)"
    echo "  2. google_drive_credentials.json (copy from above)"
    echo "  3. .env (with INSTAGRAM_IG_USER_ID and FACEBOOK_PAGE_ID)"
    echo ""
    read -p "Press Enter after copying files..."
fi

# Build and start
docker compose up -d --build

# Setup log rotation
sudo tee /etc/logrotate.d/daily-automation > /dev/null <<'EOF'
/home/ubuntu/youtube-auto/daily_content/*.log {
    daily
    rotate 30
    compress
    missingok
    notifempty
    create 644 ubuntu ubuntu
}
EOF

# Setup auto-update (watchtower)
docker run -d --name watchtower \
    -v /var/run/docker.sock:/var/run/docker.sock \
    containrrr/watchtower --schedule "0 3 * * *" \
    daily-automation

echo ""
echo "✅ DEPLOYMENT COMPLETE!"
echo ""
echo "📊 Check status:"
echo "   docker compose logs -f automation"
echo "   docker compose exec automation python check_status.py"
echo ""
echo "🔧 Manage:"
echo "   docker compose restart automation  # Restart"
echo "   docker compose pull && docker compose up -d  # Update"
echo ""
echo "💰 Cost: \$0/month (Oracle Always Free Tier)"
echo "🖥️ Specs: 4 ARM CPUs, 24GB RAM, 200GB SSD"