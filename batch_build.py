#!/usr/bin/env python3
"""Batch generator for YouTube videos + thumbnails."""
import asyncio
import os
import subprocess
import textwrap
import edge_tts
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "batch_output")
ASSETS_DIR = os.path.join(BASE_DIR, "batch_assets")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)

W, H = 1920, 1080
FONT_TITLE = "C:/Windows/Fonts/segoeuib.ttf"
FONT_SUB = "C:/Windows/Fonts/segoeui.ttf"
FONT_THUMB_MAIN = "C:/Windows/Fonts/impact.ttf"
FONT_THUMB_SUB = "C:/Windows/Fonts/arialbd.ttf"

VIDEOS = [
    {
        "id": "video_02",
        "title": "5 AI Tools That Will Save You 20 Hours a Week",
        "thumb_text": "SAVE 20 HOURS/WK",
        "scenes": [
            ("Save 20 Hours/Wk", "With 5 AI Productivity Tools", "Imagine freeing up twenty full hours every single week. It's completely possible if you use these five AI tools. Let me show you how."),
            ("1. Auto Scheduling", "Never manage a calendar again", "Number one: AI calendar managers. They organize your meetings, block out focus time, and handle back-and-forth scheduling without you lifting a finger."),
            ("2. Email Summaries", "Inbox zero in 5 minutes", "Number two: smart email summarizers. Instead of reading hundreds of emails, get a daily digest with action items prioritized for you."),
            ("3. Document Intelligence", "Read 100 pages in 10 seconds", "Number three: document analysis tools. Upload any long PDF or report and ask questions directly. No more manual searching."),
            ("4. Automated Workflows", "Connect every app you use", "Number four: AI workflow builders. Connect your apps, sync data automatically, and let background tasks run 24/7."),
            ("5. AI Note Taker", "Every detail captured", "Number five: automated meeting notes. Capture every action item, decision, and transcript live without writing a thing."),
            ("Start Saving Time", "Subscribe for more workflows", "Which of these five will save you the most time? Comment below and subscribe for more weekly automation tips.")
        ]
    },
    {
        "id": "video_03",
        "title": "How to Build a Faceless Income Stream with AI (2026)",
        "thumb_text": "FACELESS INCOME",
        "scenes": [
            ("Faceless AI Income", "Complete Beginner Guide", "You don't need to show your face or use your voice to build a successful digital channel. Here is the exact blueprint."),
            ("Step 1: Topic Selection", "Target high-demand niches", "First, pick a niche with high CPM and broad appeal, like tech summaries, finance facts, or animated explainers."),
            ("Step 2: Scripting", "Structure for max retention", "Second, use AI tools to generate scripts with strong hooks in the first five seconds to maximize watch time."),
            ("Step 3: Visual Automation", "Code visuals or use AI templates", "Third, build your visuals automatically. Use code-based animation tools or stock media pipelines."),
            ("Step 4: Voice Synthesis", "Studio quality narration", "Fourth, apply realistic neural text-to-speech. Modern voice engines sound indistinguishable from human recording."),
            ("Step 5: Scale & Repeat", "Build a automated library", "Finally, post consistently. Use scheduling tools to upload and manage multiple videos every week."),
            ("Build Yours Today", "Subscribe for more strategies", "Building a channel takes consistency. Subscribe now to get our step-by-step templates in the next video.")
        ]
    }
]

def make_slide(title, subtitle, path):
    img = Image.new("RGB", (W, H), (15, 18, 35))
    d = ImageDraw.Draw(img)

    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(15 + 30 * t), int(18 + 25 * t), int(35 + 80 * t)))

    d.rectangle([W // 2 - 100, 320, W // 2 + 100, 330], fill=(0, 220, 180))

    f_title = ImageFont.truetype(FONT_TITLE, 100)
    f_sub = ImageFont.truetype(FONT_SUB, 48)

    tw = d.textlength(title, font=f_title)
    d.text(((W - tw) / 2, 380), title, font=f_title, fill=(255, 255, 255))

    sw = d.textlength(subtitle, font=f_sub)
    if sw > W - 200:
        wrapped = textwrap.fill(subtitle, 40)
        d.multiline_text(((W - sw) / 2, 540), wrapped, font=f_sub, fill=(180, 220, 240), align="center", spacing=12)
    else:
        d.text(((W - sw) / 2, 540), subtitle, font=f_sub, fill=(180, 220, 240))

    img.save(path)

def make_thumbnail(main_text, path):
    tw_w, tw_h = 1280, 720
    img = Image.new("RGB", (tw_w, tw_h), (10, 15, 30))
    d = ImageDraw.Draw(img)

    for y in range(tw_h):
        t = y / tw_h
        d.line([(0, y), (tw_w, y)], fill=(int(10 + 60 * t), int(15 + 30 * t), int(30 + 100 * t)))

    f_main = ImageFont.truetype(FONT_THUMB_MAIN, 110)
    f_sub = ImageFont.truetype(FONT_THUMB_SUB, 55)

    d.text((60, 180), main_text, font=f_main, fill=(0, 220, 255))
    d.text((60, 320), "AUTOMATED GUIDE", font=f_sub, fill=(255, 255, 255))

    d.rectangle([0, tw_h - 120, tw_w, tw_h], fill=(240, 50, 50))
    d.text((60, tw_h - 90), "2026 EDITION", font=f_sub, fill=(255, 255, 255))

    img.save(path)

async def synth(text, path, voice="en-US-GuyNeural", retries=5):
    for attempt in range(retries):
        try:
            comm = edge_tts.Communicate(text, voice)
            await comm.save(path)
            return
        except Exception as e:
            if attempt == retries - 1:
                raise
            await asyncio.sleep(2 * (attempt + 1))

async def process_video(vid_data):
    vid_id = vid_data["id"]
    print(f"\n--- Processing {vid_id}: {vid_data['title']} ---")

    v_assets = os.path.join(ASSETS_DIR, vid_id)
    os.makedirs(v_assets, exist_ok=True)

    segs = []
    for i, (title, subtitle, narration) in enumerate(vid_data["scenes"]):
        slide_path = os.path.join(v_assets, f"slide_{i:02d}.png")
        audio_path = os.path.join(v_assets, f"voice_{i:02d}.mp3")

        make_slide(title, subtitle, slide_path)
        if not (os.path.exists(audio_path) and os.path.getsize(audio_path) > 1000):
            await synth(narration, audio_path)

        seg_path = os.path.join(v_assets, f"seg_{i:02d}.mp4")
        subprocess.run([
            "ffmpeg", "-y", "-loop", "1", "-i", slide_path, "-i", audio_path,
            "-c:v", "libx264", "-tune", "stillimage", "-c:a", "aac",
            "-pix_fmt", "yuv420p", "-shortest", "-r", "30", seg_path
        ], check=True, capture_output=True)
        segs.append(seg_path)

    concat_txt = os.path.join(v_assets, "concat.txt")
    with open(concat_txt, "w") as f:
        for seg in segs:
            f.write(f"file '{seg.replace(os.sep, '/')}'\n")

    final_mp4 = os.path.join(OUT_DIR, f"{vid_id}.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-c", "copy", final_mp4
    ], check=True, capture_output=True)

    thumb_path = os.path.join(OUT_DIR, f"{vid_id}_thumb.png")
    make_thumbnail(vid_data["thumb_text"], thumb_path)

    print(f"SUCCESS: Generated {final_mp4} and {thumb_path}")

async def main():
    for vid in VIDEOS:
        await process_video(vid)

if __name__ == "__main__":
    asyncio.run(main())
