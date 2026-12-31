#!/usr/bin/env python3
"""Generate a YouTube thumbnail (1280x720) for the video."""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
W, H = 1280, 720
FONT = "C:/Windows/Fonts/impact.ttf"
FONT2 = "C:/Windows/Fonts/arialbd.ttf"

img = Image.new("RGB", (W, H), (12, 14, 30))
d = ImageDraw.Draw(img)

# radial-ish gradient
for y in range(H):
    t = y / H
    d.line([(0, y), (W, y)], fill=(int(12 + 50 * t), int(14 + 40 * t), int(45 + 120 * t)))

# big "7"
f7 = ImageFont.truetype(FONT, 520)
d.text((40, 80), "7", font=f7, fill=(90, 200, 255))

# tool title
f_big = ImageFont.truetype(FONT2, 88)
lines = ["FREE AI TOOLS", "THAT REPLACE", "$1,000+ SOFTWARE"]
y = 120
for ln in lines:
    d.text((340, y), ln, font=f_big, fill=(255, 255, 255))
    y += 100

# bottom highlight bar
d.rectangle([0, H - 150, W, H], fill=(230, 40, 40))
f_bar = ImageFont.truetype(FONT2, 64)
d.text((40, H - 118), "MUST HAVE IN 2026", font=f_bar, fill=(255, 255, 255))

img.save(os.path.join(OUT, "thumbnail.png"))
print("thumbnail saved")
