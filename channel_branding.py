#!/usr/bin/env python3
"""Generate and apply channel branding assets (banner, avatar, watermark, About copy).

YouTube Data API can set the banner (channelBanners.insert), channel description /
keywords (channels.update brandingSettings) and watermark (watermarks.set).
Channel display name and profile picture (avatar) have no API support: change
them manually in YouTube Studio using the files in branding/.
"""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from media_engine import FONT_BOLD, FONT_REG, load_font

BASE_DIR = Path(__file__).parent
BRANDING_DIR = BASE_DIR / "branding"

CHANNEL_NAME = "AI Without Hype"
TAGLINE = "Real tools. Real limits. New video daily."
DESCRIPTION = (
    "Practical, honest AI guides — a new video every day.\n\n"
    "Each guide tests AI tools for productivity, research, coding, creative work, "
    "and real client services, then walks through the workflow step by step, "
    "including the limits, costs, and mistakes to avoid. No hype, no income "
    "promises, no \"replace your job\" claims.\n\n"
    "Production note: scripts, voiceover, and visuals are AI-assisted and reviewed "
    "before each video's scheduled publish time (15:00 UTC daily). Tool features "
    "and pricing change quickly, so verify current details before paying.\n\n"
    "Educational content only — not financial, legal, or medical advice."
)
KEYWORDS = (
    '"AI tools" "AI tutorials" "practical AI" "AI productivity" "AI research" '
    '"AI coding" "AI for creatives" "AI workflow" "honest AI reviews" "daily AI guide"'
)

# Palette shared with the video slides (ai_productivity) for a consistent look.
BG_TOP = (7, 14, 32)
BG_BOTTOM = (18, 39, 74)
ACCENT = (56, 189, 248)
ACCENT2 = (250, 204, 21)
TEXT = (245, 248, 255)
MUTED = (199, 213, 238)


def _vertical_gradient(size, top, bottom):
    width, height = size
    img = Image.new("RGB", size, top)
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / max(1, height - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.line([(0, y), (width, y)], fill=color)
    return img


def _add_glow(img, center, radius, color, alpha, blur):
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    cx, cy = center
    draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=color + (alpha,))
    overlay = overlay.filter(ImageFilter.GaussianBlur(blur))
    img.paste(overlay, (0, 0), overlay)


def _add_grid(img, spacing=96, alpha=12):
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    width, height = img.size
    for x in range(0, width, spacing):
        draw.line([(x, 0), (x, height)], fill=(255, 255, 255, alpha), width=1)
    for y in range(0, height, spacing):
        draw.line([(0, y), (width, y)], fill=(255, 255, 255, alpha), width=1)
    img.paste(overlay, (0, 0), overlay)


def _fit_font(draw, text, font_path, max_size, max_width, min_size=24):
    size = max_size
    while size > min_size:
        font = load_font(font_path, size)
        bbox = draw.textbbox((0, 0), text, font=font)
        if bbox[2] - bbox[0] <= max_width:
            return font
        size -= 2
    return load_font(font_path, min_size)


def _text_metrics(draw, text, font):
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1], bbox[0], bbox[1]


def _draw_centered(draw, text, font, center_x, top_y, fill):
    width, _, offset_x, offset_y = _text_metrics(draw, text, font)
    draw.text((center_x - width / 2 - offset_x, top_y - offset_y), text, font=font, fill=fill)
    return width


def _draw_tracked(draw, text, font, center_x, top_y, fill, tracking):
    widths = [draw.textlength(char, font=font) for char in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x = center_x - total / 2
    for char, char_width in zip(text, widths):
        draw.text((x, top_y), char, font=font, fill=fill)
        x += char_width + tracking
    return total


def make_banner(path, width=2560, height=1440):
    """2560x1440 channel banner; all key text sits inside the 1235x338 safe area."""
    img = _vertical_gradient((width, height), BG_TOP, BG_BOTTOM)
    _add_grid(img, spacing=96, alpha=10)
    _add_glow(img, (width - 360, 250), 520, ACCENT, 60, 120)
    _add_glow(img, (360, height - 260), 460, ACCENT2, 38, 120)
    _add_glow(img, (250, 260), 300, (167, 139, 250), 36, 110)

    # Subtle decorative rings outside the safe text zone.
    rings = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ring_draw = ImageDraw.Draw(rings)
    for radius in (300, 430, 560):
        ring_draw.ellipse(
            [width - 520 - radius, height - 380 - radius, width - 520 + radius, height - 380 + radius],
            outline=(255, 255, 255, 20), width=2,
        )
    img.paste(rings, (0, 0), rings)
    draw = ImageDraw.Draw(img)
    cx = width // 2
    safe_left, safe_top, safe_width, safe_height = 662, 551, 1235, 338
    safe_bottom = safe_top + safe_height

    eyebrow_font = load_font(FONT_BOLD, 32)
    eyebrow_y = safe_top + 34
    _draw_tracked(draw, "PRACTICAL AI GUIDES", eyebrow_font, cx, eyebrow_y, ACCENT, 8)

    title_font = _fit_font(draw, "AI WITHOUT HYPE", FONT_BOLD, 132, safe_width - 80)
    title_y = eyebrow_y + 64
    first, second = "AI WITHOUT ", "HYPE"
    w1, _, ox1, oy1 = _text_metrics(draw, first, title_font)
    w2, _, ox2, oy2 = _text_metrics(draw, second, title_font)
    total_w = w1 + w2
    x = cx - total_w / 2
    draw.text((x - ox1, title_y - oy1), first, font=title_font, fill=TEXT)
    draw.text((x + w1 - ox2, title_y - oy2), second, font=title_font, fill=ACCENT2)
    title_h = _text_metrics(draw, "AI WITHOUT HYPE", title_font)[1]

    tagline_font = _fit_font(draw, TAGLINE, FONT_REG, 48, safe_width - 120)
    tagline_y = title_y + title_h + 34
    _draw_centered(draw, TAGLINE, tagline_font, cx, tagline_y, MUTED)
    tagline_h = _text_metrics(draw, TAGLINE, tagline_font)[1]

    bar_y = min(tagline_y + tagline_h + 34, safe_bottom - 26)
    draw.rounded_rectangle([cx - 110, bar_y, cx - 4, bar_y + 8], radius=4, fill=ACCENT)
    draw.rounded_rectangle([cx + 4, bar_y, cx + 110, bar_y + 8], radius=4, fill=ACCENT2)

    img.save(path, "PNG", optimize=True)
    return path


def make_avatar(path, size=800):
    """800x800 profile picture that stays readable after YouTube's circular crop."""
    img = _vertical_gradient((size, size), BG_TOP, BG_BOTTOM)
    _add_grid(img, spacing=64, alpha=8)
    _add_glow(img, (190, 170), 260, ACCENT, 80, 90)
    _add_glow(img, (640, 650), 240, ACCENT2, 50, 90)

    cx = size // 2
    # Ring kept inside the circular crop.
    ring = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse(
        [cx - 356, cx - 356, cx + 356, cx + 356], outline=(255, 255, 255, 30), width=4
    )
    img.paste(ring, (0, 0), ring)
    draw = ImageDraw.Draw(img)

    ai_font = load_font(FONT_BOLD, 330)
    ai_w, ai_h, ai_ox, ai_oy = _text_metrics(draw, "AI", ai_font)
    ai_top = 178
    draw.text((cx - ai_w / 2 - ai_ox, ai_top - ai_oy), "AI", font=ai_font, fill=TEXT)

    bar_top = ai_top + ai_h + 54
    draw.rounded_rectangle([cx - 128, bar_top, cx - 8, bar_top + 20], radius=10, fill=ACCENT)
    draw.rounded_rectangle([cx + 8, bar_top, cx + 128, bar_top + 20], radius=10, fill=ACCENT2)

    label_font = load_font(FONT_BOLD, 46)
    label_y = bar_top + 54
    widths = [draw.textlength(ch, font=label_font) for ch in "NO HYPE"]
    tracking = 12
    total = sum(widths) + tracking * (len("NO HYPE") - 1)
    x = cx - total / 2
    for ch, ch_w in zip("NO HYPE", widths):
        draw.text((x, label_y), ch, font=label_font, fill=MUTED)
        x += ch_w + tracking

    img.save(path, "PNG", optimize=True)
    return path


def make_watermark(path, size=150):
    """150x150 transparent watermark shown on channel videos (bottom-right)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    pad = 9
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad], radius=30,
        fill=(7, 14, 32, 215), outline=(255, 255, 255, 70), width=3,
    )
    font = load_font(FONT_BOLD, 62)
    w, h, ox, oy = _text_metrics(draw, "AI", font)
    draw.text(((size - w) / 2 - ox, 30 - oy), "AI", font=font, fill=TEXT + (255,))
    draw.rounded_rectangle([size / 2 - 30, 100, size / 2 - 3, 108], radius=4, fill=ACCENT + (255,))
    draw.rounded_rectangle([size / 2 + 3, 100, size / 2 + 30, 108], radius=4, fill=ACCENT2 + (255,))
    img.save(path, "PNG", optimize=True)
    return path


def generate_assets(out_dir=BRANDING_DIR):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    return {
        "banner": make_banner(out_dir / "banner_2560x1440.png"),
        "avatar": make_avatar(out_dir / "avatar_800.png"),
        "watermark": make_watermark(out_dir / "watermark_150.png"),
    }


def apply_branding(assets=None):
    """Apply banner, About description/keywords and watermark via YouTube Data API."""
    from googleapiclient.http import MediaFileUpload
    from youtube_uploader import get_authenticated_service

    assets = assets or generate_assets()
    youtube = get_authenticated_service()
    channel_id = youtube.channels().list(part="id", mine=True).execute()["items"][0]["id"]
    results = {}

    banner = youtube.channelBanners().insert(
        media_body=MediaFileUpload(str(assets["banner"]), mimetype="image/png", resumable=False)
    ).execute()
    results["banner"] = banner.get("url", "uploaded")

    updated = youtube.channels().update(
        part="brandingSettings",
        body={
            "id": channel_id,
            "brandingSettings": {
                "channel": {
                    "description": DESCRIPTION,
                    "keywords": KEYWORDS,
                    "defaultLanguage": "en",
                }
            },
        },
    ).execute()
    results["description"] = bool(updated.get("brandingSettings", {}).get("channel", {}).get("description"))

    watermark = youtube.watermarks().set(
        channelId=channel_id,
        body={"timing": {"type": "offsetFromStart", "offsetMs": "0"}},
        media_body=MediaFileUpload(str(assets["watermark"]), mimetype="image/png", resumable=False),
    )
    # watermarks.set replies 204 with an empty gzip body, which trips httplib2's decoder.
    watermark.headers["accept-encoding"] = "identity"
    watermark.execute()
    results["watermark"] = True
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate-only", action="store_true", help="Only write branding images locally")
    args = parser.parse_args()
    assets = generate_assets()
    print("Generated:", {k: str(v) for k, v in assets.items()})
    if args.generate_only:
        return
    results = apply_branding(assets)
    print("Applied via YouTube API:", results)
    print("Manual steps in YouTube Studio: set channel name + handle, upload branding/avatar_800.png")


if __name__ == "__main__":
    main()
