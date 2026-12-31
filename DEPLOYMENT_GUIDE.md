# 🌐 CLOUD DEPLOYMENT GUIDE
## Run Daily Automation 24/7 - Even When Laptop Is Off

---

## 🎯 QUICK COMPARISON

| Option | Cost | Difficulty | Persistence | Best For |
|--------|------|------------|-------------|----------|
| **VPS + Docker** | $4-6/mo | Medium | ✅ Full | Production, reliability |
| **Railway/Render** | $5/mo | Easy | ✅ Volumes | Quick deploy, managed |
| **GitHub Actions** | **Free** | Easy | ❌ Artifacts only | Budget, testing |
| **Fly.io** | ~$5/mo | Medium | ✅ Volumes | Global, Docker-native |

---

## 🏆 OPTION 1: VPS + DOCKER (RECOMMENDED)
**Full control, persistent storage, runs forever for ~$5/month**

### Prerequisites
- VPS with 2GB RAM, 1 vCPU, 25GB SSD (DigitalOcean, Linode, Vultr, Hetzner)
- Domain/subdomain (optional, for dashboard)
- SSH access

### 1. Provision VPS (2 minutes)
```bash
# DigitalOcean: Create Droplet -> Ubuntu 22.04 -> $6/mo (1GB RAM, 25GB)
# Linode: Nanode 1GB -> $5/mo
# Vultr: Cloud Compute -> $6/mo
# Hetzner: CX22 -> €4.50/mo (best value)
```

### 2. Initial Server Setup
```bash
# SSH into your server
ssh root@YOUR_SERVER_IP

# Update and install Docker
apt-get update && apt-get install -y docker.io docker-compose-plugin git
systemctl enable --now docker

# Create app user (security)
adduser --disabled-password --gecos "" automation
usermod -aG docker automation
su - automation
```

### 3. Deploy Application
```bash
# Clone your repo
git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git
cd YOUR_REPO/youtube-auto

# Copy credentials (from your laptop)
# youtube_credentials.json, google_drive_credentials.json, .env
scp -r ~/youtube-auto/*.json ~/youtube-auto/.env automation@YOUR_IP:~/YOUR_REPO/youtube-auto/

# Build and start
docker compose up -d --build

# Check logs
docker compose logs -f automation
```

### 4. Verify It's Running
```bash
# Check container status
docker compose ps

# View automation logs
docker compose exec automation tail -f /app/daily_content/automation.log

# Check next run time
docker compose exec automation cat /etc/cron.d/daily-automation
```

### 5. Optional: Add Monitoring
```bash
# Install watchtower for auto-updates
docker run -d --name watchtower -v /var/run/docker.sock:/var/run/docker.sock containrrr/watchtower --schedule "0 3 * * *"
```

---

## 🚂 OPTION 2: RAILWAY (EASIEST MANAGED)
**Deploy in 5 minutes, no server management**

### 1. Push to GitHub
```bash
git add .
git commit -m "Add Docker deployment"
git push origin main
```

### 2. Deploy on Railway
1. Go to [railway.app](https://railway.app) → "New Project" → "Deploy from GitHub"
2. Select your repo → `youtube-auto` folder
3. Railway auto-detects Dockerfile
4. Add environment variables in Railway dashboard:
   - `INSTAGRAM_IG_USER_ID`
   - `FACEBOOK_PAGE_ID`
   - `TZ=UTC`
5. Add **Persistent Volume** (Settings → Volumes):
   - Mount path: `/app/daily_content`
   - Size: 10GB
6. Add **Secret Files** (Settings → Files):
   - Upload `youtube_credentials.json` → path: `/app/youtube_credentials.json`
   - Upload `google_drive_credentials.json` → path: `/app/google_drive_credentials.json`

### 3. Configure Cron
Railway doesn't run cron by default. Add to `Dockerfile` or use Railway's **Cron Jobs** feature:
```bash
# In Railway dashboard → Cron Jobs
# Schedule: "0 2 * * *" (2 AM UTC)
# Command: python daily_automation.py
```

---

## 🪰 OPTION 3: FLY.IO (DOCKER-NATIVE)
**Global deployment, persistent volumes, great CLI**

### 1. Install flyctl
```bash
# Windows
iwr https://fly.io/install.ps1 -useb | iex

# Or download from https://fly.io/docs/hands-on/install-flyctl/
```

### 2. Deploy
```bash
cd youtube-auto

# Launch (creates fly.toml)
fly launch --name your-automation --region ord --no-deploy

# Create persistent volume
fly volumes create daily_content --size 10 --region ord

# Set secrets
fly secrets set INSTAGRAM_IG_USER_ID=your_id FACEBOOK_PAGE_ID=your_id

# Deploy secret files (fly doesn't support secret files directly, use volume)
# Mount credentials volume instead:
fly volumes create credentials --size 1 --region ord

# Update fly.toml with mounts:
# [mounts]
#   source = "daily_content"
#   destination = "/app/daily_content"
#   source = "credentials"
#   destination = "/app/credentials"

# Deploy
fly deploy
```

---

## 🆓 OPTION 4: GITHUB ACTIONS (FREE)
**No server cost, but limited persistence**

### Setup (One-time)
1. Push repo to GitHub
2. Go to repo **Settings → Secrets and variables → Actions**
3. Add these **Repository Secrets**:

| Secret Name | Value |
|-------------|-------|
| `YOUTUBE_CREDENTIALS` | Full content of `youtube_credentials.json` |
| `GOOGLE_DRIVE_CREDENTIALS` | Full content of `google_drive_credentials.json` |
| `YOUTUBE_TOKEN` | `base64 -w 0 youtube_token.pickle` (after first auth) |
| `GOOGLE_DRIVE_TOKEN` | `base64 -w 0 google_drive_token.pickle` |
| `INSTAGRAM_IG_USER_ID` | Your Instagram Business Account ID |
| `FACEBOOK_PAGE_ID` | Your Facebook Page ID |

### First Run (Local → Get Tokens)
```bash
# Run locally once to authenticate and get tokens
python youtube_uploader.py
python drive_uploader.py

# Encode tokens for GitHub Secrets
base64 -w 0 youtube_token.pickle
base64 -w 0 google_drive_token.pickle
# Copy outputs to GitHub Secrets
```

### Limitations
- ❌ No persistent storage between runs (videos lost after workflow)
- ❌ 6-hour timeout (video generation + upload must finish)
- ❌ Tokens must be manually rotated when expired
- ✅ **Completely free**
- ✅ Runs on GitHub's servers 24/7

### Artifacts
Videos/thumbnails saved as **GitHub Actions Artifacts** (30-day retention). Download from Actions tab.

---

## 🔐 CREDENTIALS CHECKLIST (ALL OPTIONS)

| File/Secret | Required For | How to Get |
|-------------|--------------|------------|
| `youtube_credentials.json` | YouTube upload | Google Cloud Console → OAuth 2.0 Client (Desktop) |
| `google_drive_credentials.json` | Video hosting | Copy from YouTube credentials (same account) |
| `youtube_token.pickle` | YouTube auth persistence | Run `python youtube_uploader.py` once locally |
| `google_drive_token.pickle` | Drive auth persistence | Run `python drive_uploader.py` once locally |
| `INSTAGRAM_IG_USER_ID` | Instagram posting | Graph API Explorer → `me/accounts` |
| `FACEBOOK_PAGE_ID` | Facebook posting | Graph API Explorer → `me/accounts` |

---

## 📊 MONITORING & MAINTENANCE

### Health Checks
```bash
# VPS/Docker
docker compose exec automation python check_status.py

# Railway
railway run python check_status.py

# Fly.io
fly ssh console -C "python check_status.py"
```

### Log Rotation (prevent disk full)
```bash
# Add to crontab or Dockerfile
# Keep last 30 days of logs
0 3 * * * find /app/daily_content -name "*.log" -mtime +30 -delete
```

### Backup Strategy
```bash
# Daily backup of state + credentials
# VPS: Use rsync to another server or S3
# Railway/Fly: Volumes are automatically backed up
```

---

## 🚀 QUICK START: YOUR RECOMMENDED PATH

### For Production (Recommended)
```bash
# 1. Get a $5/mo VPS (Hetzner CX22 = €4.50/mo best value)
# 2. Run these commands on VPS:
ssh root@YOUR_IP
apt-get update && apt-get install -y docker.io docker-compose-plugin git
adduser --disabled-password --gecos "" automation
usermod -aG docker automation
su - automation
git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git
cd YOUR_REPO/youtube-auto
# 3. Copy credentials from laptop:
scp youtube-auto/*.json youtube-auto/.env automation@YOUR_IP:~/YOUR_REPO/youtube-auto/
# 4. Deploy:
docker compose up -d --build
# 5. Done! Runs daily at 2 AM UTC forever.
```

### For Free (GitHub Actions)
```bash
# 1. Push to GitHub
# 2. Add secrets in GitHub repo settings
# 3. Run locally once to get tokens:
python youtube_uploader.py && python drive_uploader.py
base64 -w 0 youtube_token.pickle  # → Add to GitHub Secrets
base64 -w 0 google_drive_token.pickle  # → Add to GitHub Secrets
# 4. Workflow runs daily at 2 AM UTC free forever.
```

---

## 🆘 TROUBLESHOOTING

| Issue | Solution |
|-------|----------|
| Container exits immediately | Check `docker compose logs automation` - usually missing credentials |
| "No space left on device" | Add log rotation, increase volume size |
| YouTube quota exceeded | Quota resets daily at midnight PT - automation handles gracefully |
| Tokens expired | Re-run auth locally, update secrets/volume |
| Cron not running | Check `crontab -l` inside container, verify timezone |
| Instagram/Facebook fails | Verify Business account IDs, check token permissions |

---

## 💡 PRO TIPS

1. **Use Hetzner Cloud** - Best price/performance (€4.50/mo for 2 vCPU, 4GB RAM, 40GB SSD)
2. **Enable auto-updates** - Watchtower container keeps Docker images current
3. **Monitor with UptimeRobot** - Free HTTP checks on your dashboard endpoint
4. **Use Cloudflare Tunnel** - Secure access to dashboard without opening ports
5. **Rotate tokens monthly** - Schedule reminder to re-auth and update secrets

---

**Your automation will now run 24/7/365, generating and uploading content while you sleep! 🌙🚀**