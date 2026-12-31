#!/usr/bin/env python3
"""Build videos 04 and 05 for the batch."""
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

VIDEOS = [
    {
        "id": "video_04",
        "title": "3 AI Research Tools That Make Google Obsolete",
        "thumb_text": "KILL GOOGLE",
        "scenes": [
            ("Stop Using Google", "For Deep Research", "Stop wasting hours clicking through search results. These three AI research tools read, synthesize, and cite sources for you in seconds."),
            ("1. Perplexity Deep Research", "PhD-level answers in minutes", "Number one: Perplexity's Deep Research mode. It reads dozens of sources, cross-references them, and delivers a cited report. Free tier available."),
            ("2. Consensus", "Scientific consensus instantly", "Number two: Consensus. It searches peer-reviewed papers and tells you exactly what the scientific consensus is on any question. No more cherry-picking."),
            ("3. Elicit", "Automate literature reviews", "Number three: Elicit. Upload a research question and it finds relevant papers, extracts key findings, and builds a synthesis table automatically."),
            ("Research 10x Faster", "Subscribe for more AI workflows", "Which tool will you try first? Comment below and subscribe for more research automation guides."),
        ]
    },
    {
        "id": "video_05",
        "title": "Why 2026 Is the Year AI Replaces Your Office Software",
        "thumb_text": "AI REPLACES OFFICE",
        "scenes": [
            ("2026: AI Replaces Office", "The Subscription Era Ends", "Microsoft 365 costs $70/year. Google Workspace $72. But in 2026, AI tools are replacing every single Office app for free. Here's why."),
            ("Word → AI Writers", "Draft, edit, format automatically", "First: Word. AI writers now draft, edit, format, and even cite sources. What took hours takes minutes. The writing assistant is built into every tool now."),
            ("Excel → AI Spreadsheets", "Formulas, charts, analysis done", "Second: Excel. AI spreadsheet tools write complex formulas, build pivot tables, create charts, and find insights automatically. No more VLOOKUP nightmares."),
            ("PowerPoint → AI Presentations", "Slides generated from outlines", "Third: PowerPoint. Paste an outline and get a designed presentation in seconds. AI handles layout, images, animations, and speaker notes."),
            ("Outlook → AI Email", "Inbox managed for you", "Fourth: Outlook. AI email clients draft replies, summarize threads, schedule meetings, and prioritize what matters. Inbox zero becomes default."),
            ("Teams/Meet → AI Meetings", "Notes, action items, transcripts", "Fifth: Meetings. AI joins calls, takes perfect notes, extracts action items, and sends summaries. You just show up."),
            ("The Stack Is Free", "Cancel subscriptions in 2026", "Every category above has a free AI alternative now. The question isn't if you'll switch — it's when. Subscribe to stay ahead."),
        ]
    }
]

def make_slide(title, subtitle, path):
    img = Image.new("RGB", (W, H), (15, 18, 35))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / H
        t = t * t * (3 - 2 * t)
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
    print(f"SUCCESS: Generated {final_mp4}")

async def main():
    for vid in VIDEOS:
        await process_video(vid)

if __name__ == "__main__":
    asyncio.run(main())