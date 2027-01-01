#!/usr/bin/env python3
"""
Daily automation pipeline.

1. Pick the next format-2 theme + paired title/hook (base library or evolved).
2. Build ~24 scenes with script_engine.
3. Synthesize neural voice (edge-tts, gTTS fallback), master audio, render animated
   designed slides, burn captions and a progress bar into a 1280x720 MP4.
4. Make an honest 1280x720 thumbnail and chaptered metadata.
5. Upload to YouTube scheduled for a future publish time (private + publishAt;
   YouTube publishes it automatically), host on Drive for Instagram/Facebook
   Reels, and persist run state in knowledge/state.json.
"""
import asyncio
import json
import os
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).parent


def _path_env(name, default):
    value = os.environ.get(name, "").strip()
    return Path(value) if value else default


CONTENT_DIR = _path_env("YTAUTO_CONTENT_DIR", BASE_DIR / "daily_content")
VIDEOS_DIR = CONTENT_DIR / "videos"
THUMBS_DIR = CONTENT_DIR / "thumbnails"
META_DIR = CONTENT_DIR / "metadata"
ASSETS_DIR = _path_env("YTAUTO_ASSETS_DIR", BASE_DIR / "daily_assets")
KNOWLEDGE_DIR = _path_env("YTAUTO_KNOWLEDGE_DIR", BASE_DIR / "knowledge")
STATE_FILE = KNOWLEDGE_DIR / "state.json"
EVOLVED_FILE = KNOWLEDGE_DIR / "evolved_topics.json"
LOG_FILE = CONTENT_DIR / "automation.log"
DRY_RUN = os.environ.get("YTAUTO_DRY_RUN", "").strip().lower() in {"1", "true", "yes"}
FORCE = os.environ.get("YTAUTO_FORCE", "").strip().lower() in {"1", "true", "yes"}
DEFAULT_PUBLISH_UTC = "15:00"


def _parse_publish_utc(value):
    try:
        hh, mm = (int(part) for part in str(value).strip().split(":"))
        if 0 <= hh < 24 and 0 <= mm < 60:
            return hh, mm
    except (TypeError, ValueError):
        pass
    hh, mm = DEFAULT_PUBLISH_UTC.split(":")
    return int(hh), int(mm)


def next_publish_at(now=None, taken=(), publish_utc=None):
    """Next UTC daily publish slot (RFC 3339) at least 1 hour away, skipping taken dates."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    raw = os.environ.get("YTAUTO_PUBLISH_UTC", DEFAULT_PUBLISH_UTC) if publish_utc is None else publish_utc
    hh, mm = _parse_publish_utc(raw)
    candidate = now.astimezone(timezone.utc).replace(hour=hh, minute=mm, second=0, microsecond=0)
    if candidate <= now.astimezone(timezone.utc) + timedelta(minutes=60):
        candidate += timedelta(days=1)
    taken_dates = {str(t)[:10] for t in taken if t}
    while candidate.date().isoformat() in taken_dates:
        candidate += timedelta(days=1)
    return candidate.strftime("%Y-%m-%dT%H:%M:%SZ")


def future_publish_dates(state, now=None):
    now_s = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return [
        v.get("publish_at") for v in state.get("videos_created", [])
        if v.get("publish_at") and v["publish_at"] > now_s
    ]

# Load .env file if exists
ENV_FILE = BASE_DIR / ".env"
if ENV_FILE.exists():
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip()

for d in [VIDEOS_DIR, THUMBS_DIR, META_DIR, KNOWLEDGE_DIR]:
    d.mkdir(parents=True, exist_ok=True)

from content_library import DAILY_TOPICS, is_valid_pair  # noqa: E402
from script_engine import build_scenes, chapter_spans, format_timestamp  # noqa: E402
import media_engine  # noqa: E402

BASE_BY_THEME = {t["theme"]: t for t in DAILY_TOPICS}

# Honest, theme-level description copy. First line is keyword + value (~150 chars).
THEME_SEO = {
    "ai_productivity": {
        "lead": "A practical guide to five AI tools that save time at work: what each one does, how to use it in three steps, and the honest limits to know.",
        "tags": ["ai productivity", "ai tools", "workflow automation", "time management", "productivity tips"],
        "hashtags": ["#AITools", "#AIProductivity", "#Productivity", "#Automation"],
    },
    "ai_money": {
        "lead": "An honest look at five AI-assisted services real clients pay for: what the work involves, how to deliver it step by step, and the limits to know.",
        "tags": ["ai services", "ai freelancing", "client services", "ai business", "practical ai"],
        "hashtags": ["#AITools", "#AIServices", "#Freelancing", "#SmallBusiness"],
    },
    "ai_research": {
        "lead": "How to research faster with AI without getting fooled: five tools, a cited-answer workflow, and the mistakes that spread bad information.",
        "tags": ["ai research", "research tools", "literature review", "fact checking", "academic research"],
        "hashtags": ["#AITools", "#AIResearch", "#ResearchTips", "#FactChecking"],
    },
    "ai_coding": {
        "lead": "A practical guide to five AI coding tools: what each one does, how to use it in three steps, and the limits every developer should respect.",
        "tags": ["ai coding", "ai programming", "coding tools", "developer productivity", "software development"],
        "hashtags": ["#AITools", "#AICoding", "#Programming", "#DeveloperTips"],
    },
    "ai_creative": {
        "lead": "A practical guide to five AI creative tools: what each does, how to use it in three steps, and the licensing and disclosure rules to respect.",
        "tags": ["ai creative", "ai design", "ai video", "content creation", "generative ai"],
        "hashtags": ["#AITools", "#AICreative", "#ContentCreation", "#GenerativeAI"],
    },
}
DEFAULT_SEO = {
    "lead": "A practical, honest guide to five AI tools: what each one does, how to use it in three steps, and the limits to know.",
    "tags": ["ai tools", "ai guide", "productivity", "technology", "practical ai"],
    "hashtags": ["#AITools", "#AI", "#Technology", "#HowTo"],
}


# ============================================================
# STATE MANAGEMENT
# ============================================================
def load_state():
    if STATE_FILE.exists():
        with open(STATE_FILE, encoding="utf-8") as f:
            state = json.load(f)
        state.setdefault("used_titles", [])
        state.setdefault("videos_created", [])
        state.setdefault("uploads", {})
        return state
    return {"last_run": None, "videos_created": [], "uploads": {}, "day_count": 0, "used_titles": []}


def save_state(state):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def log(msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_evolved_topics():
    """Load valid format-2 evolved titles/hooks (empty on any problem)."""
    if not EVOLVED_FILE.exists():
        return []
    try:
        data = json.loads(EVOLVED_FILE.read_text(encoding="utf-8"))
        topics = []
        for item in data.get("topics", []):
            theme_name = item.get("theme")
            if item.get("format") != 2 or theme_name not in BASE_BY_THEME:
                continue
            titles = [" ".join(str(t).split()) for t in item.get("titles", []) if isinstance(t, str)]
            hooks = [" ".join(str(h).split()).upper() for h in item.get("hooks", []) if isinstance(h, str)]
            pairs = [(t, h) for t, h in zip(titles, hooks) if is_valid_pair(t, h)]
            if not pairs:
                continue
            topics.append({
                "theme": theme_name,
                "titles": [p[0] for p in pairs],
                "hooks": [p[1] for p in pairs],
                "origin": "evolved",
                "created": str(item.get("created", "")),
            })
        return topics
    except Exception as e:
        log(f"[WARN] Could not load evolved topics: {e}")
        return []


def topic_candidates(theme):
    """Base + evolved title/hook pairs for one theme, de-duplicated by title."""
    pairs, origins = [], {}
    for title, hook in zip(theme.get("titles", []), theme.get("hooks", [])):
        if is_valid_pair(title, hook) and title not in origins:
            pairs.append((title, hook))
            origins[title] = "base"
    for evolved in load_evolved_topics():
        if evolved["theme"] != theme["theme"]:
            continue
        for title, hook in zip(evolved["titles"], evolved["hooks"]):
            if title not in origins:
                pairs.append((title, hook))
                origins[title] = "evolved"
    return pairs, origins


def pick_daily_topic(state):
    """Rotate themes daily, rotate title/hook pairs per theme, avoid recent titles."""
    day = int(state.get("day_count", 0))
    theme = DAILY_TOPICS[day % len(DAILY_TOPICS)]
    pairs, origins = topic_candidates(theme)
    if not pairs:
        raise RuntimeError(f"No valid title/hook candidates for {theme['theme']}")
    used = set(state.get("used_titles", []))
    fresh = [i for i, (title, _) in enumerate(pairs) if title not in used]
    pool = fresh or list(range(len(pairs)))
    prior = sum(1 for v in state.get("videos_created", []) if v.get("theme") == theme["theme"])
    title, hook = pairs[pool[prior % len(pool)]]
    return theme, title, hook, origins[title]


# ============================================================
# METADATA
# ============================================================
def generate_metadata(title, theme, hook, scenes, timings, publish_at=None):
    publish_at = publish_at or next_publish_at()
    seo = THEME_SEO.get(theme["theme"], DEFAULT_SEO)
    spans = chapter_spans(scenes, timings)
    tool_names = [s["title"] for s in scenes if s.get("kind") == "tool_intro"]
    chapters = [
        {"time": format_timestamp(span["start"]), "title": span["title"], "start": round(span["start"], 2)}
        for span in spans
    ]
    chapter_lines = [f"{c['time']} {c['title']}" for c in chapters]
    tags = list(dict.fromkeys(seo["tags"] + tool_names))[:10]
    while len(tags) < 5:
        tags.append(f"ai {theme['theme']}")
        tags = list(dict.fromkeys(tags))
    description = "\n".join([
        seo["lead"],
        "",
        f"Tools covered: {', '.join(tool_names)}.",
        "",
        "Chapters",
        *chapter_lines,
        "",
        "Subscribe for one practical, honest AI guide every day.",
        "Which tool will you try first? Tell me in the comments.",
        "",
        " ".join(seo["hashtags"]),
    ])
    return {
        "title": title,
        "description": description,
        "tags": tags,
        "categoryId": "28",
        "privacyStatus": "private",
        "publishAt": publish_at,
        "chapters": chapters,
        "theme": theme["theme"],
        "hook": hook,
    }


def generate_social_captions(title, theme):
    seo = THEME_SEO.get(theme["theme"], DEFAULT_SEO)
    hashtags = seo["hashtags"]
    ig_caption = (
        f"{title}\n\n{seo['lead']}\n\n"
        f"Full step-by-step breakdown on YouTube (link in bio).\n\n{' '.join(hashtags[:5])}"
    )
    fb_caption = (
        f"{title}\n\n{seo['lead']}\n\n"
        f"Which tool will you try first? Tell us in the comments.\n\n{' '.join(hashtags[:3])}"
    )
    return ig_caption, fb_caption


# ============================================================
# UPLOAD FUNCTIONS
# ============================================================
def upload_youtube(video_file, thumbnail_file, metadata, captions_file=None):
    """Upload to YouTube using direct Data API v3."""
    log(f"[CLOUD] Uploading to YouTube: {metadata['title'][:60]}...")
    try:
        from youtube_uploader import upload_video as yt_upload

        result = yt_upload(video_file, metadata, thumbnail_file, captions_file=captions_file)
        log(f"[OK] YouTube upload successful! Video ID: {result['video_id']}")
        log(f"[OK] URL: {result['url']}")
        return True, json.dumps(result), ""
    except FileNotFoundError as e:
        log(f"[WARN] YouTube credentials not configured: {e}")
        log("[INFO] Falling back to manual upload - metadata saved for YouTube Studio")
        return False, "", "Credentials not configured - manual upload needed"
    except Exception as e:
        log(f"[FAIL] YouTube upload failed: {str(e)[:200]}")
        return False, "", str(e)[:200]


def upload_instagram_reel(video_url, caption):
    """Post a Reel to Instagram via direct Graph API."""
    log("[IG] Uploading to Instagram Reels...")
    ig_id = os.environ.get("INSTAGRAM_IG_USER_ID", "")
    if not ig_id:
        log("[WARN] INSTAGRAM_IG_USER_ID not set - skipping Instagram")
        return False
    try:
        from social_uploader import post_instagram_reel
        result = post_instagram_reel(ig_id, video_url, caption)
        log(f"[OK] Instagram Reel posted! ID: {result.get('id')}")
        return True
    except Exception as e:
        log(f"[FAIL] Instagram post failed: {str(e)[:200]}")
        return False


def upload_facebook_reel(video_url, caption):
    """Post a Reel to Facebook Page via direct Graph API."""
    log("[FB] Uploading to Facebook Reels...")
    page_id = os.environ.get("FACEBOOK_PAGE_ID", "")
    if not page_id:
        log("[WARN] FACEBOOK_PAGE_ID not set - skipping Facebook")
        return False
    try:
        from social_uploader import post_facebook_reel
        result = post_facebook_reel(page_id, video_url, caption)
        log(f"[OK] Facebook Reel published! ID: {result.get('id')}")
        return True
    except Exception as e:
        log(f"[FAIL] Facebook post failed: {str(e)[:200]}")
        return False


# ============================================================
# MAIN DAILY AUTOMATION
# ============================================================
async def run_daily_automation():
    log("=" * 60)
    log("DAILY AUTOMATION STARTED")
    log("=" * 60)

    state = load_state()
    today = datetime.now().date().isoformat()

    # Check if already ran today
    if state.get("last_run") == today and not FORCE:
        log("Already ran today. Skipping.")
        return

    theme, title, hook, origin = pick_daily_topic(state)
    video_id = f"daily_{today.replace('-', '')}"

    log(f"[TOPIC] {theme['theme']} ({theme['label']}) — origin: {origin}")
    log(f"[TITLE] {title}")
    log(f"[HOOK] {hook}")

    scenes = build_scenes(theme, title=title, hook=hook)
    log(f"[SCRIPT] {len(scenes)} scenes, {sum(len(s['narration'].split()) for s in scenes)} words")

    video_path = VIDEOS_DIR / f"{video_id}.mp4"
    thumb_path = THUMBS_DIR / f"{video_id}.png"
    meta_path = META_DIR / f"{video_id}.json"
    captions_path = META_DIR / f"{video_id}.srt"

    log("[VIDEO] Generating voice, slides, captions and final video...")
    result = await media_engine.generate_video(
        video_id, scenes, video_path, theme["theme"],
        logger=log, assets_dir=ASSETS_DIR / video_id,
    )
    shutil.copyfile(result["srt_path"], captions_path)
    duration = result["duration"]
    log(
        f"[OK] Video: {video_path} ({video_path.stat().st_size / 1e6:.1f} MB, "
        f"{duration:.1f}s, {result['caption_count']} captions)"
    )

    log("[THUMB] Generating thumbnail...")
    media_engine.create_thumbnail(title, hook, theme["theme"], thumb_path)
    log(f"[OK] Thumbnail: {thumb_path}")

    publish_at = next_publish_at(taken=future_publish_dates(state))
    metadata = generate_metadata(title, theme, hook, scenes, result["timings"], publish_at=publish_at)
    log(f"[SCHEDULE] YouTube publish time: {publish_at}")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    log(f"[OK] Metadata: {meta_path} ({len(metadata['chapters'])} chapters, {len(metadata['tags'])} tags)")

    yt_success, youtube_id, captions_uploaded = False, None, False
    ig_success, fb_success = False, False

    if DRY_RUN:
        log("[DRY RUN] Skipping YouTube, Drive, Instagram and Facebook uploads")
    else:
        yt_success, yt_output, _ = upload_youtube(video_path, thumb_path, metadata, captions_file=captions_path)
        if yt_success and yt_output:
            try:
                yt_info = json.loads(yt_output)
                youtube_id = yt_info.get("video_id")
                captions_uploaded = bool(yt_info.get("captions_uploaded"))
            except Exception:
                pass

    ig_caption, fb_caption = generate_social_captions(title, theme)
    captions_json_path = META_DIR / f"{video_id}_captions.json"
    with open(captions_json_path, "w", encoding="utf-8") as f:
        json.dump({"instagram": ig_caption, "facebook": fb_caption}, f, indent=2)

    if not DRY_RUN:
        drive_url = None
        try:
            from drive_uploader import upload_video_to_drive
            drive_result = upload_video_to_drive(video_path)
            drive_url = drive_result["direct_download"]
            log(f"[OK] Video hosted on Google Drive: {drive_url[:60]}...")
        except Exception as e:
            log(f"[WARN] Google Drive hosting failed: {str(e)[:150]}")

        if drive_url:
            ig_success = upload_instagram_reel(drive_url, ig_caption)
            fb_success = upload_facebook_reel(drive_url, fb_caption)
        else:
            log("[WARN] Skipping Instagram/Facebook - no hosted video URL")

    # Update state
    state["last_run"] = today
    state["day_count"] = state.get("day_count", 0) + 1
    state["videos_created"].append({
        "id": video_id,
        "title": title,
        "theme": theme["theme"],
        "hook": hook,
        "origin": origin,
        "youtube_id": youtube_id,
        "date": today,
        "duration": round(duration, 1),
        "video": str(video_path),
        "thumbnail": str(thumb_path),
        "captions": str(captions_path),
        "youtube_uploaded": yt_success,
        "publish_at": publish_at if yt_success else None,
        "captions_uploaded": captions_uploaded,
        "instagram_uploaded": ig_success,
        "facebook_uploaded": fb_success,
    })
    state["uploads"][video_id] = {
        "youtube": yt_success,
        "youtube_id": youtube_id,
        "publish_at": publish_at if yt_success else None,
        "captions": captions_uploaded,
        "instagram": ig_success,
        "facebook": fb_success,
        "timestamp": datetime.now().isoformat(),
    }
    state["used_titles"] = (state.get("used_titles", []) + [title])[-30:]
    save_state(state)

    log("=" * 60)
    log("DAILY AUTOMATION COMPLETE")
    log("=" * 60)
    log(f"[VID] Video: {video_path}")
    log(f"[THUMB] Thumb: {thumb_path}")
    log(f"[LOG] Meta: {meta_path}")
    log(f"[LOG] Captions: {captions_path}")
    log(f"[CLOUD] YouTube: {'[OK]' if yt_success else '[SKIP]'}")
    log(f"[CLOUD] Instagram: {'[OK]' if ig_success else '[SKIP]'}")
    log(f"[CLOUD] Facebook: {'[OK]' if fb_success else '[SKIP]'}")
    log("")


if __name__ == "__main__":
    asyncio.run(run_daily_automation())
