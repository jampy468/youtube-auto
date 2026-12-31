#!/usr/bin/env python3
"""Check automation status and show dashboard."""
import json
from pathlib import Path
from datetime import datetime, timedelta

BASE_DIR = Path(__file__).parent
STATE_FILE = BASE_DIR / "daily_content" / "automation_state.json"
LOG_FILE = BASE_DIR / "daily_content" / "automation.log"
VIDEOS_DIR = BASE_DIR / "daily_content" / "videos"

def main():
    print("=" * 70)
    print("[DASHBOARD] DAILY AUTOMATION STATUS DASHBOARD")
    print("=" * 70)
    
    # Load state
    if STATE_FILE.exists():
        with open(STATE_FILE) as f:
            state = json.load(f)
    else:
        state = {}
    
    print(f"\n[DATE] Last Run: {state.get('last_run', 'Never')}")
    print(f"[COUNT] Day Count: {state.get('day_count', 0)}")
    print(f"[VID] Videos Created: {len(state.get('videos_created', []))}")
    
    # Recent videos
    videos = state.get('videos_created', [])
    if videos:
        print(f"\n[VID] RECENT VIDEOS (last 7):")
        for v in videos[-7:]:
            yt_status = "[OK]" if v.get('youtube_uploaded') else "[FAIL]"
            size_mb = Path(v['video']).stat().st_size / 1e6 if Path(v['video']).exists() else 0
            print(f"  {yt_status} {v['date']} | {v['title'][:50]}... ({size_mb:.1f} MB)")
    
    # Upload status
    uploads = state.get('uploads', {})
    if uploads:
        print(f"\n[CLOUD] UPLOAD STATUS:")
        for vid, ups in list(uploads.items())[-7:]:
            yt = "[OK]" if ups.get('youtube') else "[FAIL]"
            ig = "[OK]" if ups.get('instagram') else "[FAIL]"
            fb = "[OK]" if ups.get('facebook') else "[FAIL]"
            print(f"  {vid}: YT:{yt} IG:{ig} FB:{fb}")
    
    # Disk usage
    if VIDEOS_DIR.exists():
        total_size = sum(f.stat().st_size for f in VIDEOS_DIR.glob("*.mp4"))
        count = len(list(VIDEOS_DIR.glob("*.mp4")))
        print(f"\n[DISK] STORAGE: {count} videos, {total_size/1e9:.2f} GB")
    
    # Recent logs
    if LOG_FILE.exists():
        print(f"\n[LOG] RECENT LOGS (last 10 lines):")
        with open(LOG_FILE) as f:
            lines = f.readlines()
        for line in lines[-10:]:
            print(f"  {line.rstrip()}")
    
    # Next scheduled run
    last = state.get('last_run')
    if last:
        last_dt = datetime.fromisoformat(last)
        next_dt = last_dt + timedelta(days=1)
        next_dt = next_dt.replace(hour=2, minute=0, second=0)
        print(f"\n[TIME] Next Scheduled Run: {next_dt.strftime('%Y-%m-%d %H:%M')}")
    
    print("\n" + "=" * 70)

if __name__ == "__main__":
    main()