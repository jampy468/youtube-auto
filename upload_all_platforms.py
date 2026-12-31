#!/usr/bin/env python3
"""
Unified upload & scheduling script for YouTube, Instagram, and Facebook.
Handles quota limits, scheduling, and cross-platform posting.
"""
import os
import json
import subprocess
import time
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).parent
OUT_DIR = BASE_DIR / "output"
BATCH_DIR = BASE_DIR / "batch_output"
PRO_THUMBS = BASE_DIR / "pro_thumbnails"

# Video metadata for all 5 videos
VIDEOS = [
    {
        "id": "video_01",
        "file": OUT_DIR / "video.mp4",
        "title": "7 Free AI Tools That Replace $1,000+ of Software (2026)",
        "description": "7 free AI tools that replace over $1,000/month of paid software in 2026.\n\n🔹 AI spreadsheet analysis\n🔹 Free AI voice generation\n🔹 AI image generation\n🔹 AI code & document editing (biggest saver)\n🔹 AI video generation\n🔹 AI transcription & meeting notes\n🔹 AI web research\n\nWhich one are you trying first? Tell me in the comments.\nSubscribe for new AI tools every week.\n\n#AITools #FreeAI #Productivity #Tech2026",
        "tags": ["ai tools", "free ai tools", "ai productivity", "ai software", "tech 2026", "ai hacks", "free software", "artificial intelligence"],
        "categoryId": "28",
        "privacyStatus": "private",
        "thumbnail": OUT_DIR / "video_01_v1_hype.png",  # best variant
        "schedule_days_from_now": 0,  # today
    },
    {
        "id": "video_02",
        "file": BATCH_DIR / "video_02.mp4",
        "title": "5 AI Tools That Will Save You 20 Hours a Week",
        "description": "Stop wasting time on manual tasks. These 5 AI automation tools will save you 20+ hours every single week.\n\n1️⃣ Auto Scheduling - Never manage a calendar again\n2️⃣ Email Summaries - Inbox zero in 5 minutes\n3️⃣ Document Intelligence - Read 100 pages in 10 seconds\n4️⃣ Automated Workflows - Connect every app you use\n5️⃣ AI Note Taker - Every detail captured automatically\n\nWhich saves you the most time? Comment below!\nSubscribe for weekly automation tips.\n\n#AIProductivity #Automation #TimeManagement #AITools",
        "tags": ["ai productivity", "automation", "time management", "ai tools", "workflow automation", "productivity hacks"],
        "categoryId": "28",
        "privacyStatus": "private",
        "thumbnail": OUT_DIR / "video_02_v2_hype.png",
        "schedule_days_from_now": 1,
    },
    {
        "id": "video_03",
        "file": BATCH_DIR / "video_03.mp4",
        "title": "How to Build a Faceless Income Stream with AI (2026)",
        "description": "You don't need to show your face or use your voice to build a successful channel. Here's the complete blueprint.\n\n📋 Step 1: Pick a high-CPM niche\n✍️ Step 2: Script for retention with AI\n🎨 Step 3: Automate visuals (code or templates)\n🎙️ Step 4: Neural voice synthesis\n📅 Step 5: Schedule & scale\n\nBuilding a channel takes consistency. Subscribe for templates!\n\n#FacelessChannel #AIIncome #PassiveIncome #ContentCreation #2026",
        "tags": ["faceless channel", "ai income", "passive income", "content creation", "youtube automation", "ai business"],
        "categoryId": "28",
        "privacyStatus": "private",
        "thumbnail": OUT_DIR / "video_03_v1_money.png",
        "schedule_days_from_now": 2,
    },
    {
        "id": "video_04",
        "file": BATCH_DIR / "video_04.mp4",
        "title": "3 AI Research Tools That Make Google Obsolete",
        "description": "Stop clicking through pages of search results. These 3 AI research tools read, synthesize, and cite sources for you.\n\n🔬 1. Perplexity Deep Research - PhD-level answers in minutes\n📊 2. Consensus - Scientific consensus instantly\n📚 3. Elicit - Automate literature reviews\n\nResearch 10x faster. Which tool will you try?\nSubscribe for more AI research workflows.\n\n#AIResearch #Perplexity #Consensus #Elicit #Productivity",
        "tags": ["ai research", "perplexity", "consensus", "elicit", "google alternative", "research tools", "academic research"],
        "categoryId": "28",
        "privacyStatus": "private",
        "thumbnail": OUT_DIR / "video_04_v1_warning.png",
        "schedule_days_from_now": 3,
    },
    {
        "id": "video_05",
        "file": BATCH_DIR / "video_05.mp4",
        "title": "Why 2026 Is the Year AI Replaces Your Office Software",
        "description": "Microsoft 365: $70/yr. Google Workspace: $72/yr. In 2026, AI replaces ALL of them for free.\n\n📝 Word → AI Writers (draft, edit, format, cite)\n📊 Excel → AI Spreadsheets (formulas, charts, insights)\n🎨 PowerPoint → AI Presentations (slides from outline)\n📧 Outlook → AI Email (inbox zero default)\n🤝 Teams → AI Meetings (notes, actions, transcripts)\n\nCancel subscriptions. The stack is free now.\nSubscribe to stay ahead.\n\n#AI2026 #Office365 #GoogleWorkspace #Productivity #AITools",
        "tags": ["ai 2026", "microsoft office", "google workspace", "ai replacement", "productivity software", "free ai tools"],
        "categoryId": "28",
        "privacyStatus": "private",
        "thumbnail": OUT_DIR / "video_05_v1_tech.png",
        "schedule_days_from_now": 4,
    }
]

# Instagram captions (shorter, hashtag-heavy)
IG_CAPTIONS = {
    "video_01": "7 FREE AI tools replacing $1000+ software 🤯\n\n1️⃣ AI Spreadsheets\n2️⃣ AI Voice\n3️⃣ AI Images\n4️⃣ AI Code & Docs (biggest saver!)\n5️⃣ AI Video\n6️⃣ AI Transcription\n7️⃣ AI Research\n\nWhich one you trying first? 👇\nFollow for daily AI tools! 🚀\n\n#AITools #FreeAI #Productivity #ArtificialIntelligence #Tech2026 #AIHacks #Automation",
    "video_02": "Save 20 HOURS/week with these 5 AI tools ⏰\n\n1️⃣ Auto Scheduling\n2️⃣ Email Summaries\n3️⃣ Document Intelligence\n4️⃣ Automated Workflows\n5️⃣ AI Note Taker\n\nYour time is valuable. Automate the rest. 💡\nFollow for more! 👇\n\n#AIProductivity #Automation #TimeManagement #WorkflowAutomation #AITools #ProductivityHacks",
    "video_03": "Build a FACELESS income stream with AI 💰\n\nStep 1: Pick high-CPM niche\nStep 2: AI scripts with hooks\nStep 3: Automated visuals\nStep 4: Neural voiceover\nStep 5: Schedule & scale\n\nNo face, no voice, no problem. 🎬\nFollow for the blueprint! 👇\n\n#FacelessChannel #AIIncome #PassiveIncome #ContentCreator #YouTubeAutomation #AIBusiness",
    "video_04": "STOP using Google for research 🛑\n\nThese 3 AI tools do it 10x faster:\n1️⃣ Perplexity Deep Research\n2️⃣ Consensus (scientific papers)\n3️⃣ Elicit (literature reviews)\n\nResearch smarter, not harder. 🧠\nFollow for more! 👇\n\n#AIResearch #Perplexity #Consensus #Elicit #ResearchTools #Productivity #AcademicResearch",
    "video_05": "2026: The year AI REPLACES Office software 📉\n\nMS 365: $70/yr → FREE AI alternatives\n✍️ Word → AI Writers\n📊 Excel → AI Spreadsheets\n🎨 PPT → AI Presentations\n📧 Outlook → AI Email\n🤝 Teams → AI Meetings\n\nCancel your subscriptions. The stack is free. 💡\nFollow for the stack! 👇\n\n#AI2026 #Office365 #GoogleWorkspace #Productivity #AITools #FreeSoftware",
}

# Facebook captions (more conversational)
FB_CAPTIONS = {
    "video_01": "I just found 7 free AI tools that completely replace over $1,000/month of paid software. 🤯\n\nFrom AI spreadsheets that write formulas for you, to AI voice generation that sounds like a pro studio, to AI that writes code and summarizes documents in seconds...\n\nNumber 4 (AI code & docs) is the biggest money saver by far.\n\nWhich one are you trying first? Let me know in the comments! 👇\n\n#AITools #FreeAI #Productivity #Tech2026",
    "video_02": "What if I told you 5 AI tools could save you 20+ hours every single week? ⏰\n\n1. Auto-scheduling that manages your calendar\n2. Email summaries for inbox zero in 5 mins\n3. Read 100-page docs in 10 seconds\n4. Connect all your apps automatically\n5. AI meeting notes that capture everything\n\nYour time is too valuable for manual work. Full breakdown in the video! 🎬\n\n#AIProductivity #Automation #TimeManagement",
    "video_03": "Building a faceless income channel with AI - no face, no voice, no problem. 🎬\n\nThe blueprint:\n1. Pick a high-CPM niche (tech, finance, education)\n2. AI writes scripts with retention hooks\n3. Code visuals or use AI templates\n4. Neural voices sound 100% human\n5. Schedule & scale automatically\n\nI'm sharing the exact templates in the next video. Stay tuned! 👇\n\n#FacelessChannel #AIIncome #PassiveIncome #ContentCreation",
    "video_04": "Google is dead for deep research. These 3 AI tools replaced it for me:\n\n🔬 Perplexity Deep Research - PhD-level answers\n📊 Consensus - Instant scientific consensus\n📚 Elicit - Automated literature reviews\n\nResearch that used to take hours now takes minutes. 🧠\n\nWatch the full comparison! 🎬\n\n#AIResearch #Perplexity #Consensus #Elicit #Productivity",
    "video_05": "Microsoft 365 ($70/yr) + Google Workspace ($72/yr) = $142/year.\n\nIn 2026, AI replaces ALL of it for FREE:\n✍️ Word → AI Writers\n📊 Excel → AI Spreadsheets\n🎨 PowerPoint → AI Presentations\n📧 Outlook → AI Email\n🤝 Teams → AI Meetings\n\nThe subscription era is ending. Here's the free stack! 💡\n\n#AI2026 #Office365 #Productivity #FreeTools",
}

def run_composio(command):
    """Run a composio command and return result."""
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=300
        )
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", "Timeout"
    except Exception as e:
        return False, "", str(e)

def upload_youtube(video):
    """Upload a single video to YouTube via Composio."""
    print(f"\n📤 Uploading to YouTube: {video['title'][:50]}...")
    
    # Check file exists
    if not video["file"].exists():
        return False, f"File not found: {video['file']}"
    
    # Build composio command
    cmd = [
        "composio", "execute", "YOUTUBE_UPLOAD_VIDEO",
        "-d", json.dumps({
            "title": video["title"],
            "description": video["description"],
            "tags": video["tags"],
            "categoryId": video["categoryId"],
            "privacyStatus": video["privacyStatus"],
            "videoFilePath": str(video["file"]).replace("\\", "/"),
        })
    ]
    
    success, stdout, stderr = run_composio(" ".join(cmd))
    
    if success:
        print(f"✅ YouTube upload successful!")
        return True, stdout
    else:
        print(f"❌ YouTube upload failed: {stderr}")
        return False, stderr

def upload_instagram(video):
    """Upload a video to Instagram Reels via Composio."""
    print(f"\n📸 Uploading to Instagram Reels: {video['title'][:50]}...")
    
    if not video["file"].exists():
        return False, f"File not found: {video['file']}"
    
    # Instagram requires a publicly accessible URL for video
    # We'd need to host the video somewhere first
    # For now, we'll use the media creation approach
    
    # First, we'd need to upload video to a hosting service
    # Then use INSTAGRAM_POST_IG_USER_MEDIA with the URL
    # This is complex - for now return guidance
    return False, "Instagram upload requires video hosting URL. Use manual upload for now."

def upload_facebook(video):
    """Upload a video to Facebook Page via Composio."""
    print(f"\n📘 Uploading to Facebook: {video['title'][:50]}...")
    
    if not video["file"].exists():
        return False, f"File not found: {video['file']}"
    
    # Similar to Instagram - needs hosted URL
    return False, "Facebook upload requires video hosting URL. Use manual upload for now."

def main():
    print("=" * 60)
    print("🎬 UNIFIED UPLOAD & SCHEDULING SYSTEM")
    print("=" * 60)
    
    # Verify all files exist
    print("\n📁 Checking video files...")
    for v in VIDEOS:
        status = "✅" if v["file"].exists() else "❌ MISSING"
        print(f"  {status} {v['id']}: {v['file']}")
    
    print("\n🖼️  Checking thumbnails...")
    for v in VIDEOS:
        status = "✅" if v["thumbnail"].exists() else "❌ MISSING"
        print(f"  {status} {v['id']}: {v['thumbnail']}")
    
    # Schedule info
    print("\n📅 UPLOAD SCHEDULE:")
    base_date = datetime.now()
    for v in VIDEOS:
        schedule_date = base_date + timedelta(days=v["schedule_days_from_now"])
        print(f"  Day +{v['schedule_days_from_now']} ({schedule_date.strftime('%a %b %d')}): {v['title'][:50]}...")
    
    print("\n" + "=" * 60)
    print("⚠️  CURRENT LIMITATIONS:")
    print("  • YouTube API quota exhausted (resets midnight PT)")
    print("  • Instagram/Facebook require hosted video URLs")
    print("  • Best approach: Manual upload today, auto-schedule rest")
    print("=" * 60)
    
    print("\n📋 RECOMMENDED ACTION PLAN:")
    print("  1. TODAY: Manually upload Video 1 to YouTube Studio")
    print("     - Use: output/video.mp4 + output/video_01_v1_hype.png")
    print("     - Set to 'Private' or 'Scheduled' for today")
    print("")
    print("  2. TOMORROW: Run this script again for YouTube Videos 2-5")
    print("     - Quota will be reset")
    print("     - Use: python upload_all_platforms.py --upload-youtube")
    print("")
    print("  3. INSTAGRAM/FACEBOOK: Manual upload for now")
    print("     - Videos are in batch_output/")
    print("     - Thumbnails in pro_thumbnails/")
    print("     - Captions prepared in this script (IG_CAPTIONS, FB_CAPTIONS)")
    print("")
    print("  4. AUTOMATION: Set up a daily cron/task scheduler")
    print("     - Run upload script daily at 1 AM PT (after quota reset)")
    print("     - Or use YouTube Studio's built-in scheduler")
    
    # Save metadata for manual upload
    meta_file = OUT_DIR / "upload_metadata.json"
    with open(meta_file, "w") as f:
        json.dump({
            "videos": VIDEOS,
            "ig_captions": IG_CAPTIONS,
            "fb_captions": FB_CAPTIONS,
            "generated_at": datetime.now().isoformat()
        }, f, indent=2)
    
    print(f"\n💾 Metadata saved to: {meta_file}")
    print("   Contains all titles, descriptions, tags, captions for copy-paste")

if __name__ == "__main__":
    main()