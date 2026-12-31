#!/usr/bin/env python3
"""
COMPLETE DAILY AUTOMATION SYSTEM
- Generates new AI-themed video content daily
- Creates videos, thumbnails, metadata
- Uploads to YouTube, Instagram Reels, Facebook
- Schedules for optimal times
- Runs automatically every day via Windows Task Scheduler
"""
import os
import json
import asyncio
import subprocess
import textwrap
import random
from datetime import datetime, timedelta, time as dt_time
from pathlib import Path
from gtts import gTTS
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import hashlib

BASE_DIR = Path(__file__).parent
CONTENT_DIR = BASE_DIR / "daily_content"
VIDEOS_DIR = CONTENT_DIR / "videos"
THUMBS_DIR = CONTENT_DIR / "thumbnails"
META_DIR = CONTENT_DIR / "metadata"
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
STATE_FILE = KNOWLEDGE_DIR / "state.json"
EVOLVED_FILE = KNOWLEDGE_DIR / "evolved_topics.json"
LOG_FILE = CONTENT_DIR / "automation.log"

# Load .env file if exists
ENV_FILE = BASE_DIR / ".env"
if ENV_FILE.exists():
    for line in ENV_FILE.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip()

for d in [VIDEOS_DIR, THUMBS_DIR, META_DIR, KNOWLEDGE_DIR]:
    d.mkdir(parents=True, exist_ok=True)

W, H = 1920, 1080
TW_W, TW_H = 1280, 720

def find_font(names):
    """Find first available font from a list of names across platforms."""
    import platform
    system = platform.system().lower()
    
    # Common font directories by platform
    if system == "windows":
        font_dirs = [
            "C:/Windows/Fonts",
            os.path.expanduser("~/.local/share/fonts"),
        ]
    elif system == "darwin":
        font_dirs = [
            "/System/Library/Fonts",
            "/Library/Fonts",
            os.path.expanduser("~/Library/Fonts"),
        ]
    else:  # Linux
        font_dirs = [
            "/usr/share/fonts",
            "/usr/local/share/fonts",
            os.path.expanduser("~/.fonts"),
            os.path.expanduser("~/.local/share/fonts"),
        ]
    
    # Extensions to try
    extensions = [".ttf", ".TTF", ".otf", ".OTF"]
    
    for font_dir in font_dirs:
        if not os.path.exists(font_dir):
            continue
        for root, _, files in os.walk(font_dir):
            for f in files:
                fname_lower = f.lower()
                for name in names:
                    if name.lower() in fname_lower:
                        for ext in extensions:
                            if fname_lower.endswith(ext):
                                return os.path.join(root, f)
    return None

# Font fallbacks: preferred -> alternatives -> generic
FONT_BOLD = find_font(["segoeui-b", "segoeuib", "dejavusans-bold", "liberationsans-bold", "notosans-bold", "arialbd", "arial-bold"])
FONT_REG = find_font(["segoeui", "dejavusans", "liberationsans", "notosans", "arial"])
FONT_THUMB = find_font(["impact", "dejavusans-bold", "liberationsans-bold", "notosans-bold", "arialbd", "arial-bold"])
FONT_THUMB2 = find_font(["arialbd", "arial-bold", "dejavusans-bold", "liberationsans-bold", "notosans-bold"])

# Ultimate fallback to PIL default
if not FONT_BOLD:
    FONT_BOLD = None
if not FONT_REG:
    FONT_REG = None
if not FONT_THUMB:
    FONT_THUMB = None
if not FONT_THUMB2:
    FONT_THUMB2 = None

def load_font(path, size):
    """Load font with fallback to PIL default."""
    try:
        if path:
            return ImageFont.truetype(path, size)
    except Exception:
        pass
    return ImageFont.load_default()

# ============================================================
# DAILY CONTENT TEMPLATES (rotating topics)
# ============================================================
DAILY_TOPICS = [
    {
        "theme": "ai_productivity",
        "titles": [
            "5 AI Tools That Save Me 20 Hours a Week",
            "Automate Your Entire Workflow with These 3 AI Tools",
            "Stop Doing Manual Work: AI Automation Guide 2026",
            "The AI Productivity Stack That Replaces $500/Month Tools",
        ],
        "hooks": ["20 HRS", "3 TOOLS", "AUTOMATE", "$500"],
        "scenes_template": [
            ("The Problem", "Manual work wastes your time", "Most people spend hours on tasks AI can do in seconds. Here are the tools that changed everything for me."),
            ("Tool 1: {tool1}", "{tool1_desc}", "First: {tool1}. It {tool1_detail}. This alone saves me hours every week."),
            ("Tool 2: {tool2}", "{tool2_desc}", "Second: {tool2}. It {tool2_detail}. No more manual work here."),
            ("Tool 3: {tool3}", "{tool3_desc}", "Third: {tool3}. It {tool3_detail}. The game changer."),
            ("Tool 4: {tool4}", "{tool4_desc}", "Fourth: {tool4}. It {tool4_detail}. You need this."),
            ("Tool 5: {tool5}", "{tool5_desc}", "Fifth: {tool5}. It {tool5_detail}. Complete the stack."),
            ("Start Automating", "Subscribe for more workflows", "Which tool saves you the most time? Comment below and subscribe for weekly automation tips."),
        ],
        "tools_pool": [
            ("Motion", "AI calendar that plans your day", "auto-schedules tasks around meetings"),
            ("Superhuman", "AI email that writes replies", "drafts responses in your voice"),
            ("Notion AI", "Writes, summarizes, organizes", "turns messy notes into structured docs"),
            ("Zapier AI", "Connects apps without code", "builds workflows in plain English"),
            ("Otter.ai", "Meeting notes automatically", "transcribes and extracts action items"),
            ("Perplexity", "Research in seconds", "reads sources and gives cited answers"),
            ("Gamma", "Presentations from outlines", "creates slides with design automatically"),
            ("Fireflies", "Records and summarizes calls", "never miss a detail again"),
        ],
    },
    {
        "theme": "ai_money",
        "titles": [
            "How I Make $10K/Month with Faceless AI Channels",
            "The AI Side Hustle That Pays $500/Day (2026)",
            "Zero to $1K: AI Income Blueprint for Beginners",
            "Faceless YouTube Automation: Complete 2026 Guide",
        ],
        "hooks": ["$10K", "$500/DAY", "$1K", "FREE"],
        "scenes_template": [
            ("The Opportunity", "AI income is real in 2026", "People are making thousands with faceless AI content. No face, no voice, just systems. Here's the exact blueprint."),
            ("Step 1: Niche Selection", "High CPM, low competition", "Pick niches like AI tools, finance, psychology, or tech education. High ad rates, endless content."),
            ("Step 2: Content System", "AI writes, creates, posts", "Use AI for scripts, visuals, voice, and scheduling. The entire pipeline is automated."),
            ("Step 3: Monetization", "Ads, affiliates, products", "AdSense pays $10-30 CPM. Add affiliate links and digital products for 5x revenue."),
            ("Step 4: Scale", "One channel → portfolio", "Replicate the system across niches. 5 channels = 5x income with same effort."),
            ("Your First $1000", "Start this weekend", "The tools are free. The knowledge is here. Your move. Subscribe for the templates."),
        ],
        "tools_pool": [],
    },
    {
        "theme": "ai_research",
        "titles": [
            "3 AI Research Tools That Make Google Obsolete",
            "How to Research 10x Faster with AI (PhD Level)",
            "Stop Wasting Hours: AI Deep Research Guide",
            "The Research Stack That Replaces Your Assistant",
        ],
        "hooks": ["10X", "PHD", "OBSOLETE", "REPLACE"],
        "scenes_template": [
            ("The Old Way", "Google is slow for deep research", "Clicking links, reading pages, taking notes - hours gone. AI research tools do it in minutes."),
            ("Perplexity Deep Research", "PhD answers in 3 minutes", "It reads 50+ sources, cross-references, and writes a cited report. Free tier available."),
            ("Consensus", "Scientific truth instantly", "Search 200M papers. Get the actual consensus. No cherry-picking, just evidence."),
            ("Elicit", "Automate literature reviews", "Upload a question. Get synthesis tables with findings, methods, and gaps auto-extracted."),
            ("NotebookLM", "Your personal research assistant", "Upload PDFs, ask questions, get podcast summaries. Google's secret weapon."),
            ("Research Like a Pro", "Subscribe for workflows", "Which tool replaces your research workflow? Comment below. Subscribe for more."),
        ],
        "tools_pool": [],
    },
    {
        "theme": "ai_coding",
        "titles": [
            "AI Just Replaced My Entire Dev Stack (2026)",
            "Code 10x Faster: The AI Developer Workflow",
            "From Idea to App in 30 Minutes with AI",
            "The AI Tools That Make Senior Devs Obsolete",
        ],
        "hooks": ["10X", "30 MIN", "REPLACED", "SENIOR"],
        "scenes_template": [
            ("The Shift", "Coding changed forever in 2026", "AI doesn't just autocomplete - it architects, tests, deploys. Here's the new stack."),
            ("Cursor / Windsurf", "IDE that writes features", "Chat with your codebase. Refactor entire files. Generate tests. It's pair programming on steroids."),
            ("v0 / Bolt.new", "UI from text prompts", "Describe an app. Get React code. Deploy to Vercel. Zero setup."),
            ("Devin / SWE-agent", "Autonomous software engineer", "Assign a GitHub issue. It writes code, runs tests, opens PR. The first AI dev."),
            ("Continue / Codeium", "Free local alternatives", "Run models locally. Private code. No data leaves your machine. Same capabilities."),
            ("The New Developer", "Architect, don't just code", "Your value shifts from syntax to systems. Subscribe to stay ahead."),
        ],
        "tools_pool": [],
    },
    {
        "theme": "ai_creative",
        "titles": [
            "AI Video Generation: Create Viral Content in Minutes",
            "Midjourney v7 + Runway Gen-3 = Unlimited Content",
            "The AI Art Stack That Replaces Design Agencies",
            "Generate 100 Thumbnails in 10 Minutes with AI",
        ],
        "hooks": ["VIRAL", "UNLIMITED", "AGENCIES", "100 IN 10"],
        "scenes_template": [
            ("The Creative Revolution", "Design and video are now free", "Midjourney, Runway, Sora, Kling - the tools are here. Agencies charging $5K? Do it yourself."),
            ("Midjourney v7", "Photorealistic anything", "Prompts that work. Parameters that matter. Style references. Consistent characters."),
            ("Runway Gen-3 / Kling", "Video from text or image", "Cinematic shots. Consistent motion. Lip sync. The Hollywood studio in your browser."),
            ("ElevenLabs / Suno", "Audio that sounds human", "Voice cloning. Music generation. Sound effects. Studio quality, zero equipment."),
            ("The Pipeline", "Idea → Asset → Video → Post", "Automate the whole chain. 100 variations while you sleep. Schedule and forget."),
            ("Create at Scale", "Subscribe for templates", "Which tool blows your mind? Comment. Subscribe for the prompt library."),
        ],
        "tools_pool": [],
    },
]

# ============================================================
# COLOR PALETTES
# ============================================================
PALETTES = {
    "hype": {"bg": [(15,5,45), (60,10,80)], "accent": (255,60,0), "accent2": (255,200,0)},
    "tech": {"bg": [(8,12,30), (15,25,55)], "accent": (0,220,255), "accent2": (100,255,150)},
    "money": {"bg": [(5,30,15), (15,60,25)], "accent": (255,215,0), "accent2": (255,255,100)},
    "warning": {"bg": [(50,5,5), (80,15,15)], "accent": (255,0,0), "accent2": (255,100,0)},
    "clean": {"bg": [(20,20,35), (35,35,55)], "accent": (100,200,255), "accent2": (255,180,100)},
}

# ============================================================
# STATE MANAGEMENT
# ============================================================
def load_state():
    if STATE_FILE.exists():
        with open(STATE_FILE, encoding="utf-8") as f:
            state = json.load(f)
        state.setdefault("used_titles", [])
        return state
    return {"last_run": None, "videos_created": [], "uploads": {}, "day_count": 0, "used_titles": []}

def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

def load_evolved_topics():
    """Load variants produced by evolve.py (validated, empty on any problem)."""
    if not EVOLVED_FILE.exists():
        return []
    try:
        data = json.loads(EVOLVED_FILE.read_text(encoding="utf-8"))
        return [
            t for t in data.get("topics", [])
            if t.get("theme") and t.get("titles") and t.get("scenes_template")
        ]
    except Exception as e:
        log(f"[WARN] Could not load evolved topics: {e}")
        return []

def log(msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # Replace emojis for Windows console compatibility
    emoji_map = {
        "🤖": "[BOT]", "🎯": "[TARGET]", "🎬": "[VIDEO]", "🖼️": "[THUMB]",
        "☁️": "[CLOUD]", "✅": "[OK]", "❌": "[FAIL]", "⚠️": "[WARN]",
        "📝": "[NOTE]", "📅": "[DATE]", "🔢": "[COUNT]", "📹": "[VID]",
        "💾": "[DISK]", "📋": "[LOG]", "⏰": "[TIME]", "🚀": "[GO]",
        "🤖": "[BOT]", "🎨": "[ART]", "📊": "[STATS]", "📁": "[DIR]",
        "🔧": "[FIX]", "📈": "[GROWTH]", "🔐": "[SECURE]", "💡": "[IDEA]",
    }
    safe_msg = msg
    for emoji, text in emoji_map.items():
        safe_msg = safe_msg.replace(emoji, text)
    line = f"[{timestamp}] {safe_msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

# ============================================================
# VIDEO GENERATION
# ============================================================
def pick_daily_topic(state):
    topics = DAILY_TOPICS + load_evolved_topics()
    day = state.get("day_count", 0)
    topic = topics[day % len(topics)]
    used = set(state.get("used_titles", []))
    fresh = [t for t in topic["titles"] if t not in used]
    title = random.choice(fresh or topic["titles"])
    hook = random.choice(topic["hooks"])
    palette = random.choice(list(PALETTES.keys()))
    return topic, title, hook, palette

def build_scene_narrations(topic, hook, tools_selected=None):
    scenes = []
    tools = tools_selected or random.sample(topic.get("tools_pool", []), min(5, len(topic.get("tools_pool", []))))
    
    for i, (title_tmpl, sub_tmpl, narration_tmpl) in enumerate(topic["scenes_template"]):
        if i == 0:
            title, subtitle, narration = title_tmpl, sub_tmpl, narration_tmpl
        elif i == len(topic["scenes_template"]) - 1:
            title, subtitle, narration = title_tmpl, sub_tmpl, narration_tmpl
        else:
            tool = tools[i-1] if i-1 < len(tools) else ("AI Tool", "Does amazing things", "works automatically")
            title = title_tmpl.format(tool1=tool[0], tool2=tool[0], tool3=tool[0], tool4=tool[0], tool5=tool[0])
            subtitle = sub_tmpl.format(tool1_desc=tool[1], tool2_desc=tool[1], tool3_desc=tool[1], tool4_desc=tool[1], tool5_desc=tool[1])
            narration = narration_tmpl.format(tool1=tool[0], tool2=tool[0], tool3=tool[0], tool4=tool[0], tool5=tool[0], 
                                              tool1_detail=tool[2], tool2_detail=tool[2], tool3_detail=tool[2], tool4_detail=tool[2], tool5_detail=tool[2])
        scenes.append((title, subtitle, narration))
    return scenes

def make_slide(title, subtitle, path):
    img = Image.new("RGB", (W, H), (15, 18, 35))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        t = t * t * (3 - 2 * t)
        d.line([(0, y), (W, y)], fill=(int(15 + 30 * t), int(18 + 25 * t), int(35 + 80 * t)))
    d.rectangle([W // 2 - 100, 320, W // 2 + 100, 330], fill=(0, 220, 180))
    f_title = load_font(FONT_BOLD, 100)
    f_sub = load_font(FONT_REG, 48)
    tw = d.textlength(title, font=f_title)
    d.text(((W - tw) / 2, 380), title, font=f_title, fill=(255, 255, 255))
    sw = d.textlength(subtitle, font=f_sub)
    if sw > W - 200:
        wrapped = textwrap.fill(subtitle, 40)
        d.multiline_text(((W - sw) / 2, 540), wrapped, font=f_sub, fill=(180, 220, 240), align="center", spacing=12)
    else:
        d.text(((W - sw) / 2, 540), subtitle, font=f_sub, fill=(180, 220, 240))
    img.save(path)

def synth(text, path, lang="en", retries=3):
    """Generate speech using gTTS (Google Text-to-Speech)."""
    for attempt in range(retries):
        try:
            tts = gTTS(text=text, lang=lang, slow=False)
            tts.save(str(path))
            return
        except Exception as e:
            if attempt == retries - 1:
                raise
            time.sleep(2 * (attempt + 1))

async def generate_video(video_id, scenes, output_path):
    v_assets = BASE_DIR / "daily_assets" / video_id
    v_assets.mkdir(parents=True, exist_ok=True)
    segs = []
    for i, (title, subtitle, narration) in enumerate(scenes):
        slide_path = v_assets / f"slide_{i:02d}.png"
        audio_path = v_assets / f"voice_{i:02d}.mp3"
        make_slide(title, subtitle, slide_path)
        if not (audio_path.exists() and audio_path.stat().st_size > 1000):
            synth(narration, audio_path)
        seg_path = v_assets / f"seg_{i:02d}.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-loop", "1", "-i", str(slide_path), "-i", str(audio_path),
            "-c:v", "libx264", "-tune", "stillimage", "-c:a", "aac",
            "-pix_fmt", "yuv420p", "-shortest", "-r", "30", str(seg_path)
        ], check=True, capture_output=True)
        segs.append(seg_path)
    concat_txt = v_assets / "concat.txt"
    with open(concat_txt, "w") as f:
        for seg in segs:
            f.write(f"file '{seg.as_posix()}'\n")
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", str(output_path)
    ], check=True, capture_output=True)

# ============================================================
# THUMBNAIL GENERATION
# ============================================================
def create_thumbnail(video_id, title, hook, palette_name, output_path):
    palette = PALETTES[palette_name]
    img = Image.new("RGB", (TW_W, TW_H))
    draw = ImageDraw.Draw(img)
    
    # Gradient bg
    r1, g1, b1 = palette["bg"][0]
    r2, g2, b2 = palette["bg"][1]
    for y in range(TW_H):
        t = y / TW_H
        t = t * t * (3 - 2 * t)
        draw.line([(0, y), (TW_W, y)], fill=(int(r1 + (r2-r1)*t), int(g1 + (g2-g1)*t), int(b1 + (b2-b1)*t)))
    
    # Vignette
    for y in range(TW_H):
        for x in range(TW_W):
            dx = (x - TW_W/2) / (TW_W/2)
            dy = (y - TW_H/2) / (TW_H/2)
            dist = (dx*dx + dy*dy) ** 0.5
            if dist > 0.7:
                factor = 1 - (dist - 0.7) * 0.8
                px = img.getpixel((x, y))
                img.putpixel((x, y), tuple(int(c * factor) for c in px))
    
    draw = ImageDraw.Draw(img)
    f_main = load_font(FONT_THUMB, 110)
    f_sub = load_font(FONT_THUMB2, 55)
    
    # Hook text (big)
    draw.text((60, 180), hook, font=f_main, fill=palette["accent2"])
    draw.text((60, 320), "AUTOMATED GUIDE", font=f_sub, fill=(255, 255, 255))
    
    # Bottom bar
    draw.rectangle([0, TW_H - 120, TW_W, TW_H], fill=(240, 50, 50))
    draw.text((60, TW_H - 90), "2026 EDITION", font=f_sub, fill=(255, 255, 255))
    
    img.save(output_path)

# ============================================================
# METADATA GENERATION
# ============================================================
def generate_metadata(video_id, title, topic, hook):
    tags_map = {
        "ai_productivity": ["ai productivity", "automation", "time management", "ai tools", "workflow"],
        "ai_money": ["ai income", "passive income", "faceless channel", "make money online", "side hustle"],
        "ai_research": ["ai research", "perplexity", "consensus", "elicit", "academic research"],
        "ai_coding": ["ai coding", "cursor", "v0", "ai developer", "software engineering"],
        "ai_creative": ["ai art", "midjourney", "runway", "ai video", "generative ai"],
    }
    return {
        "title": title,
        "description": f"{title}\n\nGenerated by AI Automation System.\n\n#AI #Automation #2026 #Productivity",
        "tags": tags_map.get(topic["theme"], ["ai", "automation", "tech"]),
        "categoryId": "28",
        "privacyStatus": "private",
    }

# ============================================================
# UPLOAD FUNCTIONS (Composio)
# ============================================================
def run_composio(cmd, timeout=300):
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", "Timeout"
    except Exception as e:
        return False, "", str(e)

def upload_youtube(video_file, thumbnail_file, metadata):
    """Upload to YouTube using direct Data API v3."""
    log(f"[CLOUD] Uploading to YouTube: {metadata['title'][:50]}...")
    
    try:
        # Import here to avoid dependency if not configured
        from youtube_uploader import upload_video as yt_upload
        
        result = yt_upload(video_file, metadata, thumbnail_file)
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
    log("[BOT] DAILY AUTOMATION STARTED")
    log("=" * 60)
    
    state = load_state()
    today = datetime.now().date().isoformat()
    
    # Check if already ran today
    if state.get("last_run") == today:
        log("⚠️ Already ran today. Skipping.")
        return
    
    # Pick topic
    topic, title, hook, palette = pick_daily_topic(state)
    video_id = f"daily_{today.replace('-', '')}"
    
    log(f"📝 Topic: {topic['theme']}")
    log(f"🎬 Title: {title}")
    log(f"🎨 Palette: {palette}")
    
    # Generate scenes
    scenes = build_scene_narrations(topic, hook)
    
    # Paths
    video_path = VIDEOS_DIR / f"{video_id}.mp4"
    thumb_path = THUMBS_DIR / f"{video_id}.png"
    meta_path = META_DIR / f"{video_id}.json"
    
    # Generate video
    log("[VIDEO] Generating video...")
    await generate_video(video_id, scenes, video_path)
    log(f"[OK] Video: {video_path} ({video_path.stat().st_size / 1e6:.1f} MB)")
    
    # Generate thumbnail
    log("[THUMB] Generating thumbnail...")
    create_thumbnail(video_id, title, hook, palette, thumb_path)
    log(f"[OK] Thumbnail: {thumb_path}")
    
    # Generate metadata
    metadata = generate_metadata(video_id, title, topic, hook)
    with open(meta_path, "w") as f:
        json.dump(metadata, f, indent=2)
    log(f"[OK] Metadata: {meta_path}")
    
    # Upload to YouTube
    log("[CLOUD] Uploading to YouTube...")
    yt_success, yt_output, _ = upload_youtube(video_path, thumb_path, metadata)
    youtube_id = None
    if yt_success and yt_output:
        try:
            youtube_id = json.loads(yt_output).get("video_id")
        except Exception:
            pass
    
    # Prepare Instagram/Facebook captions
    ig_caption = f"{title}\n\nAI automation daily tip! [BOT]\n\nFollow for daily AI tools! [GO]\n\n#AI #Automation #Productivity #Tech2026 #AITools"
    fb_caption = f"{title}\n\nDaily AI automation tip. The tools are free, the time saved is real. [IDEA]\n\n#AI #Automation #Productivity"
    
    # Save captions for reference
    captions_path = META_DIR / f"{video_id}_captions.json"
    with open(captions_path, "w") as f:
        json.dump({"instagram": ig_caption, "facebook": fb_caption}, f, indent=2)
    
    # Host video on Google Drive once, then post to Instagram + Facebook
    ig_success = False
    fb_success = False
    drive_url = None
    try:
        from drive_uploader import upload_video_to_drive
        drive_result = upload_video_to_drive(video_path)
        drive_url = drive_result['direct_download']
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
        "theme": topic["theme"],
        "hook": hook,
        "origin": topic.get("origin", "base"),
        "youtube_id": youtube_id,
        "date": today,
        "video": str(video_path),
        "thumbnail": str(thumb_path),
        "youtube_uploaded": yt_success,
        "instagram_uploaded": ig_success,
        "facebook_uploaded": fb_success,
    })
    state["uploads"][video_id] = {
        "youtube": yt_success,
        "youtube_id": youtube_id,
        "instagram": ig_success,
        "facebook": fb_success,
        "timestamp": datetime.now().isoformat()
    }
    state["used_titles"] = (state.get("used_titles", []) + [title])[-30:]
    save_state(state)
    
    log("=" * 60)
    log("[OK] DAILY AUTOMATION COMPLETE")
    log("=" * 60)
    log(f"[VID] Video: {video_path}")
    log(f"[THUMB] Thumb: {thumb_path}")
    log(f"[LOG] Meta: {meta_path}")
    log(f"[LOG] Captions: {captions_path}")
    log(f"[CLOUD] YouTube: {'[OK]' if yt_success else '[FAIL]'}")
    log(f"[CLOUD] Instagram: {'[OK]' if ig_success else '[FAIL]'}")
    log(f"[CLOUD] Facebook: {'[OK]' if fb_success else '[FAIL]'}")
    log("")

if __name__ == "__main__":
    asyncio.run(run_daily_automation())