# 🤖 COMPLETE DAILY AUTOMATION SYSTEM

Fully automated daily content creation + multi-platform publishing for YouTube, Instagram Reels, and Facebook Reels.

## 🎯 What It Does (Every Day at 2 AM)

1. **Generates Fresh Content** - Rotates through 5 AI-themed topics:
   - AI Productivity Tools
   - AI Income / Faceless Channels
   - AI Research Tools
   - AI Coding Workflow
   - AI Creative Generation

2. **Produces Complete Video** - 1080p MP4 with:
   - 7-8 animated slides
   - Neural voiceover (edge-tts)
   - Professional gradient backgrounds
   - Branded accent bars

3. **Creates 3 Thumbnail Variants** - High-CTR designs:
   - Hype (red/orange)
   - Tech (cyan/blue)
   - Money (gold/green)

4. **Uploads to YouTube** - Via Composio API:
   - Auto-scheduled (private → public at optimal time)
   - SEO-optimized title, description, tags
   - Category: Science & Technology (28)

5. **Prepares Instagram/Facebook** - Ready for manual upload:
   - Platform-optimized captions
   - Hashtag strategies
   - Cross-posting metadata

## 📁 Project Structure

```
youtube-auto/
├── daily_automation.py      # Main automation engine
├── setup_scheduler.bat      # Install Windows Task (run as Admin)
├── run_now.bat              # Manual trigger
├── check_status.py          # Status dashboard
├── daily_content/           # Daily outputs
│   ├── videos/              # Generated MP4s
│   ├── thumbnails/          # Generated PNGs
│   ├── metadata/            # JSON + captions
│   ├── automation_state.json # Persistent state
│   └── automation.log       # Full execution log
└── batch_output/            # Previous batch videos
```

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install edge-tts pillow
# ffmpeg already installed in ~/.local/bin
```

### 2. Test Run (Manual)
```bash
cd youtube-auto
python daily_automation.py
```

### 3. Install Daily Scheduler (Run as Administrator)
```bash
# Right-click Command Prompt -> "Run as administrator"
setup_scheduler.bat
```

### 4. Check Status Anytime
```bash
python check_status.py
```

## ⚙️ Configuration

Edit `daily_automation.py` to customize:

**Posting Time** (line ~400):
```python
# Change schedule time in setup_scheduler.bat:
# /st 02:00  ->  2 AM daily
```

**Topics** (DAILY_TOPICS array):
```python
# Add/remove themes, titles, hooks
```

**Voice** (synth function):
```python
# Voices: en-US-GuyNeural, en-US-JennyNeural, en-GB-RyanNeural, etc.
```

**YouTube Category**:
```python
# 28 = Science & Technology
# 22 = People & Blogs
# 27 = Education
```

## 📊 Current Status

Run `python check_status.py` to see:
- Last run date
- Videos created count
- Upload success/failure
- Disk usage
- Recent logs
- Next scheduled run

## 🔧 Troubleshooting

**YouTube Quota Exceeded (429)**
- Resets daily at midnight Pacific Time
- Script handles gracefully - retry next day
- Check status: `python check_status.py`

**Instagram/Facebook Upload Fails**
- APIs require hosted video URLs (not local files)
- Current workaround: Manual upload with prepared captions
- Future: Add cloud hosting step (AWS S3, Cloudflare R2, etc.)

**Task Scheduler Not Running**
- Check Task Scheduler -> Task Scheduler Library -> DailyAIAutomation
- Verify "Run with highest privileges" is checked
- Check History tab for errors

**Missing ffmpeg**
```bash
# Already installed at:
C:\Users\jampy\.local\bin\ffmpeg.exe
# Or in Python Scripts:
C:\Users\jampy\AppData\Roaming\Python\Python313\Scripts\ffmpeg.exe
```

## 📈 Scaling Strategies

1. **Multiple Channels** - Duplicate folder, change channel auth
2. **Shorts/Reels** - Add 9:16 vertical variant generator
3. **A/B Testing** - Script already creates 3 thumbnail variants
4. **Analytics** - Add YouTube Analytics API tracking
5. **Monetization** - Auto-insert affiliate links in descriptions

## 🔐 Security Notes

- Composio tokens stored in `~/.composio/`
- Never commit `automation_state.json` or logs to git
- YouTube uploads set to `private` by default - review before public
- Instagram/Facebook require manual approval step

## 📝 Manual Upload Checklist (Daily)

When YouTube quota allows or for IG/FB:

1. Open `daily_content/metadata/latest_captions.json`
2. **YouTube Studio**: Upload video + thumbnail, copy title/description/tags
3. **Instagram Reels**: Upload video, paste IG caption
4. **Facebook Reels**: Upload video, paste FB caption
5. Schedule all for optimal times (9 AM, 1 PM, 7 PM local)

## 🎉 You're Live!

The system runs automatically every day at 2 AM. You'll build a massive content library hands-free while you focus on strategy.

**Next level**: Add the cloud hosting step for full IG/FB automation, then it's 100% hands-off.

## 🧬 Self-Evolution Loop (Weekly)

The pipeline improves itself from real performance data using only free services:

- **Daily:** each run appends `theme`, `title`, `hook`, `youtube_id` to `knowledge/state.json` and commits it back to the repo (the repo is the persistent memory between GitHub runners).
- **Weekly (Sunday 04:00 UTC or manual):** `.github/workflows/evolve.yml` runs `evolve.py`:
  - fetches YouTube stats (views/likes/comments) for uploaded videos
  - ranks themes by engagement
  - generates fresh title/hook variants from hook formulas (or Gemini if a `GEMINI_API_KEY` secret is added; falls back to heuristics on any error)
  - writes `knowledge/evolved_topics.json` (max 2 evolved topics per theme) and logs every change in `knowledge/evolution_log.md`
- **Next daily run** rotates through base + evolved topics and avoids repeating recent titles.

Trigger manually with `gh workflow run evolve.yml` or run `python evolve.py` locally.
