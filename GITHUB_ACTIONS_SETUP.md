# 🆓 GITHUB ACTIONS - FREE DAILY AUTOMATION
## Runs on GitHub's servers at 2 AM UTC daily - $0 cost forever

---

## ⚡ QUICK SETUP (5 minutes)

### 1. Push to GitHub
```bash
git add .
git commit -m "Add GitHub Actions daily automation"
git push origin main
```

### 2. Create GitHub Secrets
Go to: **Your Repo → Settings → Secrets and variables → Actions → New repository secret**

Add these **6 secrets**:

| Secret Name | Value | How to Get |
|-------------|-------|------------|
| `YOUTUBE_CREDENTIALS` | **Entire content** of `youtube_credentials.json` | Google Cloud Console → OAuth 2.0 Client → Download JSON → copy all text |
| `GOOGLE_DRIVE_CREDENTIALS` | **Entire content** of `google_drive_credentials.json` | Copy `youtube_credentials.json` (same Google account) |
| `YOUTUBE_TOKEN` | **Base64** of `youtube_token.pickle` | Run locally once: `python youtube_uploader.py` then `base64 -w 0 youtube_token.pickle` |
| `GOOGLE_DRIVE_TOKEN` | **Base64** of `google_drive_token.pickle` | Run locally once: `python drive_uploader.py` then `base64 -w 0 google_drive_token.pickle` |
| `INSTAGRAM_IG_USER_ID` | Your Instagram Business Account ID | Graph API Explorer → `GET me/accounts` → copy `instagram_business_account.id` |
| `FACEBOOK_PAGE_ID` | Your Facebook Page ID | Graph API Explorer → `GET me/accounts` → copy your Page `id` |

### 3. First Local Run (Get Tokens)
```bash
# Run once locally to authenticate and generate tokens
cd youtube-auto
python youtube_uploader.py
# → Browser opens → Sign in → Allow access → "Authentication successful!"

python drive_uploader.py
# → Browser opens → Sign in → Allow access → "Authentication successful!"

# Encode tokens for GitHub Secrets
base64 -w 0 youtube_token.pickle
# Copy output → Add as YOUTUBE_TOKEN secret

base64 -w 0 google_drive_token.pickle
# Copy output → Add as GOOGLE_DRIVE_TOKEN secret
```

### 4. Enable Workflow
1. Go to **Actions tab** in your repo
2. Click "Daily AI Automation" workflow
3. Click "Run workflow" → "Run workflow" (test run)
4. Check **Artifacts** after completion for videos/thumbnails/logs

---

## 🔄 HOW IT WORKS

```
┌─────────────────────────────────────────────────────────────┐
│                    GITHUB ACTIONS (FREE)                    │
├─────────────────────────────────────────────────────────────┤
│  Schedule: Daily 2:00 AM UTC                                │
│  Runner: ubuntu-latest (2 vCPU, 7GB RAM, 14GB SSD)         │
│  Timeout: 5 hours (300 minutes)                             │
│                                                             │
│  Each Run:                                                  │
│  1. Checkout code                                           │
│  2. Install ffmpeg + Python deps                            │
│  3. Restore credentials from secrets                        │
│  4. Run daily_automation.py                                 │
│  5. Save new tokens (output - manual secret update needed)  │
│  6. Upload artifacts (videos, thumbs, logs, state)          │
└─────────────────────────────────────────────────────────────┘
```

---

## 📦 WHAT YOU GET (Artifacts)

After each run, download from **Actions → Run → Artifacts**:

| Artifact | Contents | Retention |
|----------|----------|-----------|
| `daily-content-YYYY-MM-DD` | videos/, thumbnails/, metadata/, automation.log, automation_state.json | 30 days |

---

## ⚠️ LIMITATIONS (Free Tier Trade-offs)

| Limitation | Impact | Workaround |
|------------|--------|------------|
| **No persistence between runs** | Videos lost after 30 days | Download artifacts weekly, or upload to Drive/YouTube immediately |
| **Token rotation manual** | Tokens expire ~7 days | Set calendar reminder to re-run locally & update secrets monthly |
| **6-hour timeout** | Large videos may time out | Current videos ~30 sec - well within limit |
| **No scheduling flexibility** | Fixed at 2 AM UTC | Change cron in `.github/workflows/daily-automation.yml` |
| **No background processes** | Can't run cron daemon | Each workflow run = one video (perfect for daily) |

---

## 🔧 TOKEN ROTATION (Monthly Maintenance)

**When uploads start failing (token expired):**

```bash
# 1. Run locally to refresh tokens
cd youtube-auto
python youtube_uploader.py
python drive_uploader.py

# 2. Encode new tokens
base64 -w 0 youtube_token.pickle
base64 -w 0 google_drive_token.pickle

# 3. Update GitHub Secrets:
# Settings → Secrets → Actions → Update YOUTUBE_TOKEN & GOOGLE_DRIVE_TOKEN
```

**Pro tip:** Set a monthly calendar reminder: "Rotate YouTube/Drive tokens for GitHub Actions"

---

## 🎯 OPTIMIZATION TIPS

### Reduce Build Time (cache dependencies)
The workflow already caches `pip` packages. First run ~3 min, subsequent ~1 min.

### Smaller Videos = Faster Uploads
Current settings: 1920x1080, 30fps, ~0.6MB/video. Already optimal.

### Parallel Uploads
YouTube + Drive upload sequentially. Could parallelize but not needed.

---

## 📊 MONITORING

### Check Runs
- **Actions tab** → See all runs, status, duration
- **Artifacts** → Download videos/logs
- **Workflow summary** → Shows last 20 log lines + state

### Get Notifications
1. **Repo Settings → Notifications** → Watch "Actions" for email on failure
2. **GitHub Mobile App** → Push notifications for workflow runs
3. **Webhook** → Send to Discord/Slack (add step to workflow)

---

## 🆚 COMPARISON: GITHUB ACTIONS vs ORACLE FREE TIER

| Factor | GitHub Actions | Oracle Free Tier |
|--------|----------------|------------------|
| **Cost** | $0 | $0 |
| **Persistence** | ❌ 30-day artifacts | ✅ Forever (200GB) |
| **Token Management** | Manual monthly | Once (persistent tokens) |
| **Reliability** | GitHub SLA | Your server management |
| **Specs** | 2 vCPU, 7GB RAM | 4 ARM CPU, 24GB RAM |
| **Setup Time** | 5 min | 15 min |
| **Maintenance** | Monthly token rotation | Occasional updates |
| **Video Storage** | Download manually | Auto on disk |
| **Best For** | Testing, backup, zero-maintenance | Production, long-term |

---

## 🚀 RECOMMENDATION

**Start with GitHub Actions** (5 min setup, zero maintenance except monthly token rotation).

**Migrate to Oracle Free Tier** when you want:
- Persistent video library
- No manual token rotation
- Full server control
- Better specs for free

Both are **completely free forever**. Choose based on your preference!

---

## 📋 CHECKLIST

- [ ] Push repo to GitHub
- [ ] Add 6 secrets in GitHub Settings
- [ ] Run locally once to get tokens
- [ ] Encode tokens & add to secrets
- [ ] Trigger workflow manually (Actions tab)
- [ ] Verify artifacts download
- [ ] Set monthly calendar reminder for token rotation
- [ ] (Optional) Enable email notifications for failures

**That's it! Your automation runs free on GitHub's servers every day at 2 AM UTC.** 🎉