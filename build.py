#!/usr/bin/env python3
"""Build a faceless YouTube video: narration + animated slides -> MP4."""
import asyncio
import os
import subprocess
import textwrap

import edge_tts
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
os.makedirs(OUT, exist_ok=True)
os.makedirs(ASSETS, exist_ok=True)

W, H = 1920, 1080
FONT = "C:/Windows/Fonts/segoeuib.ttf"
FONT_LIGHT = "C:/Windows/Fonts/segoeui.ttf"

# (slide title, subtitle, narration)
SCENES = [
    ("7 Free AI Tools", "That Replace $1,000+ of Software (2026)",
     "You're about to see seven free AI tools that replace over a thousand dollars of paid software. Stick around, because number four is going to save you the most money."),

    ("The Problem", "You're paying for tools that are now free",
     "Most people are still paying monthly subscriptions for tools that now do the same thing for free, thanks to AI. I tested dozens this month, and these are the seven that actually deliver. Let's get into it."),

    ("#1  AI Spreadsheets", "Clean data. Find trends. Write formulas.",
     "Number one: AI spreadsheet analysis. Upload any messy CSV or spreadsheet, and this tool cleans it, finds the trends, and writes the formulas for you. What used to cost you a hundred dollars a month in automation software? Now it's free."),

    ("#2  AI Voice", "Studio-quality narration, no microphone",
     "Number two: free AI voice generation. You can create studio-quality narration for videos, podcasts, and presentations without a microphone. It's the exact kind of tool I'm using to make this video right now."),

    ("#3  AI Images", "Thumbnails, mockups, social graphics",
     "Number three: AI image generation. Need custom thumbnails, product mockups, or social graphics? These generators now compete directly with paid design subscriptions. You describe it, it creates it."),

    ("#4  AI Code & Docs", "The biggest money saver",
     "Number four, this is the big one. Free AI code and document editing. Whether it's writing a script, fixing code, or summarizing a ten-page report in seconds, this replaces a hundred-dollar-a-month assistant. This is where you save the most money."),

    ("#5  AI Video", "Idea to clip. No camera, no editor.",
     "Number five: AI video generation. Turn a written idea into a short clip with visuals, captions, and motion. No camera, no studio, no editing team required."),

    ("#6  AI Transcription", "Hours of audio into clean notes",
     "Number six: AI transcription and meeting notes. It transcribes audio, extracts action items, and summarizes hours of material into clean notes, in minutes. That alone is worth two subscriptions."),

    ("#7  AI Web Research", "Stop drowning in tabs",
     "Number seven: AI web research. It reads pages, pulls out key facts, and gives you a sourced summary instantly. Stop drowning in tabs. Just ask."),

    ("Subscribe", "New AI tools every week",
     "That's seven free AI tools doing the work of thousands of dollars in software. If this helped you, subscribe because I post more tools like these every week. And let me know in the comments which one you're trying first. Thanks for watching."),
]


def make_slide(title, subtitle, path):
    """Create a clean 1920x1080 gradient slide with title + subtitle."""
    img = Image.new("RGB", (W, H), (10, 12, 26))
    d = ImageDraw.Draw(img)

    # vertical gradient
    for y in range(H):
        t = y / H
        r = int(12 + 40 * t)
        g = int(14 + 30 * t)
        b = int(40 + 95 * t)
        d.line([(0, y), (W, y)], fill=(r, g, b))

    # accent bar
    d.rectangle([W // 2 - 90, 330, W // 2 + 90, 340], fill=(90, 200, 255))

    f_title = ImageFont.truetype(FONT, 120)
    f_sub = ImageFont.truetype(FONT_LIGHT, 52)

    tw = d.textlength(title, font=f_title)
    d.text(((W - tw) / 2, 380), title, font=f_title, fill=(255, 255, 255))

    sw = d.textlength(subtitle, font=f_sub)
    if sw > W - 200:
        wrapped = textwrap.fill(subtitle, 40)
        d.multiline_text(((W - sw) / 2, 560), wrapped, font=f_sub,
                         fill=(180, 210, 240), align="center", spacing=14)
    else:
        d.text(((W - sw) / 2, 560), subtitle, font=f_sub, fill=(180, 210, 240))

    img.save(path)
    return path


async def synth(text, path, voice="en-US-GuyNeural", retries=5):
    for attempt in range(retries):
        try:
            comm = edge_tts.Communicate(text, voice)
            await comm.save(path)
            return
        except Exception as e:
            if attempt == retries - 1:
                raise
            print(f"  retry {attempt+1} for {os.path.basename(path)}: {e}")
            await asyncio.sleep(2 * (attempt + 1))


async def main():
    audio_paths = []
    for i, (title, subtitle, narration) in enumerate(SCENES):
        slide = make_slide(title, subtitle, os.path.join(ASSETS, f"slide_{i:02d}.png"))
        mp3 = os.path.join(ASSETS, f"voice_{i:02d}.mp3")
        if not (os.path.exists(mp3) and os.path.getsize(mp3) > 1000):
            await synth(narration, mp3)
        audio_paths.append(mp3)
        print(f"scene {i+1}/{len(SCENES)} ready")

    # Build one segment per scene (slide image + narration audio)
    segs = []
    for i in range(len(SCENES)):
        seg = os.path.join(ASSETS, f"seg_{i:02d}.mp4")
        slide = os.path.join(ASSETS, f"slide_{i:02d}.png")
        mp3 = os.path.join(ASSETS, f"voice_{i:02d}.mp3")
        subprocess.run([
            "ffmpeg", "-y", "-loop", "1", "-i", slide, "-i", mp3,
            "-c:v", "libx264", "-tune", "stillimage", "-c:a", "aac",
            "-pix_fmt", "yuv420p", "-shortest", "-r", "30", seg,
        ], check=True, capture_output=True)
        segs.append(seg)
        print(f"segment {i+1}/{len(SCENES)} encoded")

    # Concatenate all segments
    concat = os.path.join(ASSETS, "concat.txt")
    with open(concat, "w") as f:
        for seg in segs:
            f.write(f"file '{seg.replace(os.sep, '/')}'\n")

    final = os.path.join(OUT, "video.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat,
        "-c", "copy", final,
    ], check=True, capture_output=True)
    print("FINAL:", final)


if __name__ == "__main__":
    asyncio.run(main())
