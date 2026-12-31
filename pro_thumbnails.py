#!/usr/bin/env python3
"""
Professional YouTube Thumbnail Generator
Creates high-CTR thumbnails with:
- High contrast color schemes
- Bold, readable text hierarchy
- Visual hooks (arrows, circles, highlights)
- Consistent branding
- Multiple variants per video
"""
import os
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pro_thumbnails")
os.makedirs(OUT_DIR, exist_ok=True)

W, H = 1280, 720  # 16:9 YouTube thumbnail

# Fonts
FONT_BOLD = "C:/Windows/Fonts/impact.ttf"
FONT_REGULAR = "C:/Windows/Fonts/arialbd.ttf"
FONT_LIGHT = "C:/Windows/Fonts/arial.ttf"

# Color palettes for different vibes
PALETTES = {
    "hype": {
        "bg_top": (15, 5, 45),
        "bg_bottom": (60, 10, 80),
        "accent": (255, 60, 0),
        "accent2": (255, 200, 0),
        "text_main": (255, 255, 255),
        "text_accent": (255, 255, 0),
    },
    "tech": {
        "bg_top": (8, 12, 30),
        "bg_bottom": (15, 25, 55),
        "accent": (0, 220, 255),
        "accent2": (100, 255, 150),
        "text_main": (255, 255, 255),
        "text_accent": (0, 255, 200),
    },
    "money": {
        "bg_top": (5, 30, 15),
        "bg_bottom": (15, 60, 25),
        "accent": (255, 215, 0),
        "accent2": (255, 255, 100),
        "text_main": (255, 255, 255),
        "text_accent": (255, 255, 0),
    },
    "warning": {
        "bg_top": (50, 5, 5),
        "bg_bottom": (80, 15, 15),
        "accent": (255, 0, 0),
        "accent2": (255, 100, 0),
        "text_main": (255, 255, 255),
        "text_accent": (255, 255, 0),
    },
    "clean": {
        "bg_top": (20, 20, 35),
        "bg_bottom": (35, 35, 55),
        "accent": (100, 200, 255),
        "accent2": (255, 180, 100),
        "text_main": (255, 255, 255),
        "text_accent": (255, 200, 100),
    }
}


def create_gradient_bg(palette):
    """Create a vertical gradient background with subtle noise"""
    img = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(img)
    
    r1, g1, b1 = palette["bg_top"]
    r2, g2, b2 = palette["bg_bottom"]
    
    for y in range(H):
        t = y / H
        # S-curve for more interesting gradient
        t = t * t * (3 - 2 * t)
        r = int(r1 + (r2 - r1) * t)
        g = int(g1 + (g2 - g1) * t)
        b = int(b1 + (b2 - b1) * t)
        draw.line([(0, y), (W, y)], fill=(r, g, b))
    
    # Add subtle vignette
    for y in range(H):
        for x in range(W):
            dx = (x - W/2) / (W/2)
            dy = (y - H/2) / (H/2)
            dist = math.sqrt(dx*dx + dy*dy)
            if dist > 0.7:
                factor = 1 - (dist - 0.7) * 0.8
                px = img.getpixel((x, y))
                img.putpixel((x, y), tuple(int(c * factor) for c in px))
    
    return img


def draw_text_with_stroke(draw, xy, text, font, fill, stroke_fill, stroke_width=6, anchor="mm"):
    """Draw text with a thick stroke/outline for maximum readability"""
    x, y = xy
    # Draw stroke by drawing text multiple times offset
    for dx in range(-stroke_width, stroke_width + 1):
        for dy in range(-stroke_width, stroke_width + 1):
            if dx*dx + dy*dy <= stroke_width*stroke_width:
                draw.text((x + dx, y + dy), text, font=font, fill=stroke_fill, anchor=anchor)
    # Draw main text
    draw.text((x, y), text, font=font, fill=fill, anchor=anchor)


def add_glow_effect(img, color, intensity=0.3):
    """Add a subtle glow effect to bright areas"""
    glow = img.filter(ImageFilter.GaussianBlur(radius=15))
    enhancer = ImageEnhance.Brightness(glow)
    glow = enhancer.enhance(intensity)
    return Image.blend(img, glow, 0.15)


def create_thumbnail_variants(video_data):
    """Create multiple thumbnail variants for A/B testing"""
    variants = []
    
    for i, palette_name in enumerate(video_data.get("palettes", ["hype", "tech", "money"])):
        palette = PALETTES[palette_name]
        img = create_gradient_bg(palette)
        draw = ImageDraw.Draw(img)
        
        # Variant-specific layout
        if i == 0:  # Main: Big number + title
            create_main_variant(draw, palette, video_data, W, H)
        elif i == 1:  # Split: Before/After
            create_split_variant(draw, palette, video_data, W, H)
        else:  # Emotion: Face/Reaction style
            create_emotion_variant(draw, palette, video_data, W, H)
        
        # Add subtle glow
        img = add_glow_effect(img, palette["accent"])
        
        # Save
        variant_name = f"{video_data['id']}_v{i+1}_{palette_name}.png"
        path = os.path.join(OUT_DIR, variant_name)
        img.save(path)
        variants.append(path)
        print(f"Created: {variant_name}")
    
    return variants


def create_main_variant(draw, palette, video, W, H):
    """Main variant: Big bold number/hook + clear title"""
    # Main hook number/text (left side, large)
    hook = video.get("hook", "7")
    title_lines = video.get("title_lines", ["FREE AI TOOLS", "REPLACE $1000+"])
    
    font_hook = ImageFont.truetype(FONT_BOLD, 200)
    font_title = ImageFont.truetype(FONT_BOLD, 72)
    font_sub = ImageFont.truetype(FONT_REGULAR, 48)
    
    # Draw hook (large number/text on left)
    draw_text_with_stroke(draw, (200, H//2 - 60), hook, font_hook, 
                          palette["text_main"], (0, 0, 0), 10)
    
    # Title lines (right side)
    y_start = H//2 - 100
    for j, line in enumerate(title_lines):
        draw_text_with_stroke(draw, (W - 180, y_start + j * 90), line, font_title,
                              palette["text_accent"], (0, 0, 0), 8, anchor="ra")
    
    # Bottom badge
    badge_font = ImageFont.truetype(FONT_BOLD, 42)
    draw.rounded_rectangle([W - 300, H - 80, W - 40, H - 20], radius=15, 
                           fill=palette["accent"])
    draw_text_with_stroke(draw, (W - 170, H - 50), "2026 EDITION", badge_font,
                          (0, 0, 0), palette["accent"], 4)


def create_split_variant(draw, palette, video, W, H):
    """Split variant: Before vs After visual"""
    # Vertical divider
    divider_x = W // 2
    draw.line([(divider_x, 80), (divider_x, H - 80)], fill=palette["accent"], width=4)
    
    # Left side: "BEFORE" (problem)
    font_label = ImageFont.truetype(FONT_BOLD, 48)
    font_text = ImageFont.truetype(FONT_REGULAR, 36)
    
    draw_text_with_stroke(draw, (divider_x // 2, 130), "BEFORE", font_label,
                          palette["text_accent"], (0, 0, 0), 6)
    draw_text_with_stroke(draw, (divider_x // 2, 200), "Paying $1000+/mo", font_text,
                          palette["text_main"], (0, 0, 0), 4, anchor="mm")
    draw_text_with_stroke(draw, (divider_x // 2, 260), "for Software", font_text,
                          palette["text_main"], (0, 0, 0), 4, anchor="mm")
    
    # Red X mark
    draw.line([(divider_x//2 - 60, 350), (divider_x//2 + 60, 430)], fill=(255, 50, 50), width=8)
    draw.line([(divider_x//2 + 60, 350), (divider_x//2 - 60, 430)], fill=(255, 50, 50), width=8)
    
    # Right side: "AFTER" (solution)
    draw_text_with_stroke(draw, (divider_x + divider_x//2, 130), "AFTER", font_label,
                          (0, 255, 100), (0, 0, 0), 6)
    draw_text_with_stroke(draw, (divider_x + divider_x//2, 200), "7 FREE AI Tools", font_text,
                          palette["text_main"], (0, 0, 0), 4, anchor="mm")
    draw_text_with_stroke(draw, (divider_x + divider_x//2, 260), "Do the Same Job", font_text,
                          palette["text_main"], (0, 0, 0), 4, anchor="mm")
    
    # Green checkmark
    cx, cy = divider_x + divider_x//2, 390
    draw.ellipse([cx - 50, cy - 50, cx + 50, cy + 50], outline=(0, 255, 100), width=6)
    draw.line([(cx - 20, cy), (cx - 5, cy + 15), (cx + 25, cy - 20)], fill=(0, 255, 100), width=8)
    
    # Bottom
    badge_font = ImageFont.truetype(FONT_BOLD, 40)
    draw.rounded_rectangle([W//2 - 120, H - 70, W//2 + 120, H - 20], radius=15,
                           fill=palette["accent"])
    draw_text_with_stroke(draw, (W//2, H - 45), "SAVE $$$", badge_font,
                          (0, 0, 0), palette["accent"], 4)


def create_emotion_variant(draw, palette, video, W, H):
    """Emotion variant: Reaction/face style with big arrow"""
    # Large arrow pointing to text
    arrow_color = palette["accent2"]
    cx, cy = W // 3, H // 2
    
    # Arrow shape (pointing right)
    points = [
        (cx - 80, cy - 50),
        (cx + 80, cy - 50),
        (cx + 80, cy - 90),
        (cx + 150, cy),
        (cx + 80, cy + 90),
        (cx + 80, cy + 50),
        (cx - 80, cy + 50),
    ]
    draw.polygon(points, fill=arrow_color, outline=(0, 0, 0), width=4)
    
    # Main text on right
    font_big = ImageFont.truetype(FONT_BOLD, 78)
    font_med = ImageFont.truetype(FONT_REGULAR, 42)
    
    lines = video.get("title_lines", ["FREE AI TOOLS", "REPLACE $1000+"])
    for j, line in enumerate(lines):
        color = palette["text_accent"] if j == 0 else palette["text_main"]
        draw_text_with_stroke(draw, (W - 100, H//2 - 60 + j * 100), line, font_big,
                              color, (0, 0, 0), 8, anchor="ra")
    
    # Subtitle
    draw_text_with_stroke(draw, (W - 100, H//2 + 120), "Stop Overpaying", font_med,
                          palette["text_accent"], (0, 0, 0), 6, anchor="ra")
    
    # Bottom CTA
    badge_font = ImageFont.truetype(FONT_BOLD, 42)
    draw.rounded_rectangle([W - 280, H - 80, W - 40, H - 20], radius=15,
                           fill=palette["accent"])
    draw_text_with_stroke(draw, (W - 160, H - 50), "WATCH NOW", badge_font,
                          (0, 0, 0), palette["accent"], 4)


# Video definitions with thumbnail data
VIDEOS = [
    {
        "id": "video_01",
        "title": "7 Free AI Tools That Replace $1,000+ of Software (2026)",
        "hook": "7",
        "title_lines": ["FREE AI TOOLS", "REPLACE $1K+"],
        "palettes": ["hype", "money", "tech"],
    },
    {
        "id": "video_02", 
        "title": "5 AI Tools That Will Save You 20 Hours a Week",
        "hook": "20 HR",
        "title_lines": ["SAVE 20 HOURS", "EVERY WEEK"],
        "palettes": ["tech", "hype", "clean"],
    },
    {
        "id": "video_03",
        "title": "How to Build a Faceless Income Stream with AI (2026)",
        "hook": "$0 → $10K",
        "title_lines": ["FACELESS INCOME", "BLUEPRINT"],
        "palettes": ["money", "hype", "tech"],
    },
    {
        "id": "video_04",
        "title": "3 AI Research Tools That Make Google Obsolete",
        "hook": "3",
        "title_lines": ["KILL GOOGLE", "RESEARCH FASTER"],
        "palettes": ["warning", "tech", "hype"],
    },
    {
        "id": "video_05",
        "title": "Why 2026 Is the Year AI Replaces Your Office Software",
        "hook": "2026",
        "title_lines": ["AI REPLACES", "OFFICE APPS"],
        "palettes": ["tech", "warning", "clean"],
    },
]


if __name__ == "__main__":
    print("Generating professional thumbnails...")
    for video in VIDEOS:
        print(f"\n--- {video['id']}: {video['title'][:50]} ---")
        create_thumbnail_variants(video)
    
    print(f"\n✅ All thumbnails saved to: {OUT_DIR}")