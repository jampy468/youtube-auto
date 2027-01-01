#!/usr/bin/env python3
"""Video, voice, caption and thumbnail production for the daily pipeline.

Pipeline per video:
  1. Neural TTS per scene (edge-tts), gTTS fallback on any failure.
  2. Scene audio is padded with short chapter-aware pauses and joined into one
     raw track, then mastered once (EQ, compression, loudness -15 LUFS).
  3. Every scene gets a designed 1920x1080 slide rendered with subtle zoom
     motion at 1280x720 / 30 fps. Cuts are hard, so audio and video stay in sync.
  4. Burned captions (ASS) + optional SRT, a sliding progress bar, and AAC audio
     are muxed in one final pass.
  5. Honest 1280x720 thumbnails: label pill, huge 2-4 word hook, accent bar.
"""
import asyncio
import math
import os
import platform
import subprocess
import wave
from pathlib import Path

from gtts import gTTS
from PIL import Image, ImageDraw, ImageFilter, ImageFont

try:
    import edge_tts
except Exception:  # pragma: no cover - optional at import time
    edge_tts = None

BASE_DIR = Path(__file__).parent
W, H = 1920, 1080
OUT_W, OUT_H = 1280, 720
FPS = 30
VOICE = "en-US-AndrewNeural"
VOICE_RATE = "+4%"
SR = 48000
SAMPLES_PER_FRAME = SR // FPS

AUDIO_FILTER = (
    "highpass=f=75,"
    "equalizer=f=120:t=q:w=1.0:g=1.2,"
    "equalizer=f=3200:t=q:w=1.2:g=1.5,"
    "acompressor=threshold=-18dB:ratio=3:attack=8:release=120:makeup=2,"
    "loudnorm=I=-15:TP=-1.5:LRA=9,"
    "aresample=48000"
)

PALETTES = {
    "ai_productivity": {
        "label": "AI PRODUCTIVITY",
        "bg": [(8, 15, 34), (17, 36, 70)],
        "accent": (56, 189, 248),
        "accent2": (250, 204, 21),
        "panel": (18, 32, 58),
        "outline": (42, 66, 102),
        "text": (245, 248, 255),
        "muted": (178, 194, 218),
    },
    "ai_money": {
        "label": "AI SERVICES",
        "bg": [(5, 24, 22), (10, 52, 43)],
        "accent": (52, 211, 153),
        "accent2": (253, 224, 71),
        "panel": (14, 41, 37),
        "outline": (38, 82, 72),
        "text": (245, 250, 248),
        "muted": (174, 204, 193),
    },
    "ai_research": {
        "label": "AI RESEARCH",
        "bg": [(18, 14, 46), (40, 30, 92)],
        "accent": (167, 139, 250),
        "accent2": (56, 189, 248),
        "panel": (31, 27, 68),
        "outline": (72, 62, 122),
        "text": (247, 246, 255),
        "muted": (196, 192, 224),
    },
    "ai_coding": {
        "label": "AI CODING",
        "bg": [(8, 17, 30), (18, 38, 63)],
        "accent": (45, 212, 191),
        "accent2": (251, 146, 60),
        "panel": (17, 32, 50),
        "outline": (44, 74, 102),
        "text": (244, 249, 252),
        "muted": (176, 196, 212),
    },
    "ai_creative": {
        "label": "AI CREATIVE",
        "bg": [(28, 10, 32), (66, 22, 62)],
        "accent": (244, 114, 182),
        "accent2": (251, 191, 36),
        "panel": (46, 22, 50),
        "outline": (96, 50, 92),
        "text": (255, 246, 252),
        "muted": (224, 188, 214),
    },
}


# ---------------------------------------------------------------------------
# Fonts and small drawing helpers
# ---------------------------------------------------------------------------
def _font_dirs():
    system = platform.system().lower()
    if system == "windows":
        return ["C:/Windows/Fonts", os.path.expanduser("~/.local/share/fonts")]
    if system == "darwin":
        return ["/System/Library/Fonts", "/Library/Fonts", os.path.expanduser("~/Library/Fonts")]
    return [
        "/usr/share/fonts",
        "/usr/local/share/fonts",
        os.path.expanduser("~/.fonts"),
        os.path.expanduser("~/.local/share/fonts"),
    ]


def find_font(names):
    """Find a font by exact filename first, then by lowercase substring."""
    files = []
    for font_dir in _font_dirs():
        if not os.path.exists(font_dir):
            continue
        for root, _, found in os.walk(font_dir):
            for fname in found:
                if fname.lower().endswith((".ttf", ".otf")):
                    files.append(os.path.join(root, fname))
    lowered = [(path, os.path.basename(path).lower()) for path in files]
    for name in names:
        target = name.lower()
        for path, base in lowered:
            if base == target:
                return path
    for name in names:
        target = name.lower()
        for path, base in lowered:
            if target in base:
                return path
    return None


FONT_BOLD = find_font([
    "segoeuib.ttf", "dejavusans-bold.ttf", "liberationsans-bold.ttf",
    "notosans-bold.ttf", "arialbd.ttf",
])
FONT_REG = find_font([
    "segoeui.ttf", "dejavusans.ttf", "liberationsans-regular.ttf",
    "notosans-regular.ttf", "arial.ttf",
])
FONT_THUMB = find_font([
    "impact.ttf", "dejavusans-bold.ttf", "liberationsans-bold.ttf",
    "arialbd.ttf", "segoeuib.ttf",
])


def load_font(path, size):
    try:
        if path:
            return ImageFont.truetype(path, size)
    except Exception:
        pass
    return ImageFont.load_default()


def _line_height(font, spacing=1.16):
    size = getattr(font, "size", 24) or 24
    return max(12, int(round(size * spacing)))


def wrap_text(draw, text, font, max_width, max_lines=None):
    """Word-wrap text using measured pixel widths; optionally truncate."""
    words = " ".join(str(text).split()).split(" ")
    lines, current = [], ""
    for word in words:
        trial = f"{current} {word}".strip()
        if not current or draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and draw.textlength(last + "...", font=font) > max_width:
            parts = last.rsplit(" ", 1)
            last = parts[0] if len(parts) > 1 else last[:-1]
        lines[-1] = (last.rstrip(" ,.;:") + "...") if last else "..."
    return lines


def fit_lines(draw, text, font_path, max_size, min_size, max_width, max_lines, spacing=1.16):
    """Pick the largest font size whose wrapped text fits the given box."""
    for size in range(max_size, min_size - 1, -4):
        font = load_font(font_path, size)
        lines = wrap_text(draw, text, font, max_width)
        if len(lines) <= max_lines and all(
            draw.textlength(line, font=font) <= max_width for line in lines
        ):
            return font, lines, size
    font = load_font(font_path, min_size)
    return font, wrap_text(draw, text, font, max_width, max_lines=max_lines), min_size


def draw_lines(draw, x, y, lines, font, fill, spacing=1.16, align="left", max_width=None):
    """Draw pre-wrapped lines and return the y coordinate below the block."""
    line_h = _line_height(font, spacing)
    for i, line in enumerate(lines):
        lx = x
        if align == "center" and max_width is not None:
            lx = x + (max_width - draw.textlength(line, font=font)) / 2
        draw.text((lx, y + i * line_h), line, font=font, fill=fill)
    return y + len(lines) * line_h


def draw_pill(draw, x, y, text, font, fill, text_fill, pad_x=22, pad_y=10,
              outline=None, outline_width=2):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    width, height = tw + 2 * pad_x, th + 2 * pad_y
    radius = height // 2
    draw.rounded_rectangle(
        [x, y, x + width, y + height], radius=radius, fill=fill,
        outline=outline, width=outline_width if outline else 0,
    )
    draw.text((x + pad_x - bbox[0], y + pad_y - bbox[1]), text, font=font, fill=text_fill)
    return width, height


def _make_background(theme, width, height):
    pal = PALETTES.get(theme, PALETTES["ai_productivity"])
    img = Image.new("RGB", (width, height))
    top, bottom = pal["bg"]
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / max(height - 1, 1)
        t = t * t * (3 - 2 * t)
        draw.line(
            [(0, y), (width, y)],
            fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)),
        )
    glow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.ellipse(
        [width - int(width * 0.40), -int(height * 0.28), width + int(width * 0.24), int(height * 0.62)],
        fill=(*pal["accent"], 42),
    )
    gdraw.ellipse(
        [-int(width * 0.22), height - int(height * 0.42), int(width * 0.34), height + int(height * 0.28)],
        fill=(*pal["accent2"], 26),
    )
    glow = glow.filter(ImageFilter.GaussianBlur(max(40, width // 12)))
    return Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB"), pal


# ---------------------------------------------------------------------------
# Slide design (1920x1080)
# ---------------------------------------------------------------------------
def make_slide(scene, theme, path, index=0, total=24):
    img, pal = _make_background(theme, W, H)
    draw = ImageDraw.Draw(img)
    label = scene.get("topic_label") or pal["label"]
    header_font = load_font(FONT_BOLD, 30)
    draw_pill(draw, 84, 54, label, header_font, pal["accent"], (8, 14, 24))
    tag = str(scene.get("tag", "")).strip()
    if tag:
        tag_font = load_font(FONT_BOLD, 26)
        tag_w = draw.textbbox((0, 0), tag, font=tag_font)[2] + 44
        draw_pill(
            draw, W - 84 - tag_w, 54, tag, tag_font, pal["panel"], pal["text"],
            outline=pal["outline"],
        )

    kind = scene.get("kind")
    title = scene.get("title", "")
    subtitle = scene.get("subtitle", "")
    callout = scene.get("callout", "")
    bullets = scene.get("bullets") or []

    if kind == "opener":
        x = 130
        if callout:
            call_font = load_font(FONT_BOLD, 50)
            draw_pill(draw, x, 200, callout, call_font, pal["accent2"], (12, 16, 26), pad_x=28, pad_y=13)
            top = 330
        else:
            top = 280
        font, lines, _ = fit_lines(draw, title, FONT_BOLD, 108, 64, 1560, 2)
        bottom = draw_lines(draw, x, top, lines, font, pal["text"])
        draw.rounded_rectangle([x, bottom + 32, x + 150, bottom + 44], radius=6, fill=pal["accent"])
        if subtitle:
            sub_font, sub_lines, _ = fit_lines(draw, subtitle, FONT_REG, 52, 36, 1520, 2)
            draw_lines(draw, x, bottom + 78, sub_lines, sub_font, pal["muted"])

    elif kind == "tool_intro":
        number = f"{int(scene.get('tool_number', 1)):02d}"
        num_font = load_font(FONT_BOLD, 320)
        draw.text((96, 315), number, font=num_font, fill=pal["accent"])
        draw.rounded_rectangle([548, 320, 558, 680], radius=5, fill=pal["outline"])
        x = 606
        font, lines, _ = fit_lines(draw, title, FONT_BOLD, 112, 64, 1140, 2)
        bottom = draw_lines(draw, x, 318, lines, font, pal["text"])
        draw.rounded_rectangle([x, bottom + 26, x + 124, bottom + 38], radius=6, fill=pal["accent2"])
        if subtitle:
            sub_font, sub_lines, _ = fit_lines(draw, subtitle, FONT_REG, 50, 34, 1130, 3)
            draw_lines(draw, x, bottom + 74, sub_lines, sub_font, pal["muted"])

    elif kind == "steps":
        font, lines, _ = fit_lines(draw, title, FONT_BOLD, 82, 54, 1680, 2)
        bottom = draw_lines(draw, 110, 168, lines, font, pal["text"])
        if subtitle:
            sub_font = load_font(FONT_REG, 40)
            draw.text((114, bottom + 6), subtitle, font=sub_font, fill=pal["accent2"])
            bottom += 54
        start_y = bottom + 30
        gap = 18
        count = max(1, min(3, len(bullets)))
        card_h = min(int((930 - start_y - gap * (count - 1)) / count), 176)
        card_h = max(card_h, 112)
        for i, bullet in enumerate(bullets[:3]):
            y = start_y + i * (card_h + gap)
            draw.rounded_rectangle(
                [110, y, 1810, y + card_h], radius=24, fill=pal["panel"],
                outline=pal["outline"], width=2,
            )
            badge = 76
            by = y + (card_h - badge) // 2
            draw.rounded_rectangle([146, by, 146 + badge, by + badge], radius=20, fill=pal["accent"])
            nb_font = load_font(FONT_BOLD, 40)
            nb = str(i + 1)
            nb_w = draw.textlength(nb, font=nb_font)
            draw.text((146 + (badge - nb_w) / 2, by + 15), nb, font=nb_font, fill=(8, 14, 24))
            b_font, b_lines, _ = fit_lines(draw, bullet, FONT_REG, 46, 28, 1490, 3)
            block_h = len(b_lines) * _line_height(b_font)
            draw_lines(draw, 272, y + (card_h - block_h) // 2, b_lines, b_font, pal["text"])

    elif kind == "caveat":
        warning = (251, 191, 36)
        font, lines, _ = fit_lines(draw, title, FONT_BOLD, 96, 64, 1600, 1)
        bottom = draw_lines(draw, 120, 186, lines, font, pal["text"])
        card_y = bottom + 42
        card_h = 430
        draw.rounded_rectangle(
            [120, card_y, 1800, card_y + card_h], radius=32, fill=pal["panel"],
            outline=warning, width=3,
        )
        pill_font = load_font(FONT_BOLD, 34)
        draw_pill(draw, 162, card_y + 48, "WATCH OUT", pill_font, warning, (22, 16, 6))
        msg_font, msg_lines, _ = fit_lines(draw, subtitle, FONT_BOLD, 78, 46, 1500, 3)
        draw_lines(draw, 162, card_y + 132, msg_lines, msg_font, pal["text"])

    elif kind == "bullets":
        font, lines, _ = fit_lines(draw, title, FONT_BOLD, 82, 54, 1680, 2)
        bottom = draw_lines(draw, 110, 168, lines, font, pal["text"])
        if subtitle:
            draw.text((114, bottom + 6), subtitle, font=load_font(FONT_REG, 40), fill=pal["accent2"])
            bottom += 54
        start_y = bottom + 30
        items = bullets[:3]
        if items:
            gap = 18
            count = len(items)
            card_h = int((930 - start_y - gap * (count - 1)) / count)
            card_h = max(96, min(card_h, 192))
            for i, bullet in enumerate(items):
                y = start_y + i * (card_h + gap)
                draw.rounded_rectangle(
                    [110, y, 1810, y + card_h], radius=24, fill=pal["panel"],
                    outline=pal["outline"], width=2,
                )
                draw.rounded_rectangle([110, y + 22, 124, min(y + card_h - 22, y + 112)], radius=6, fill=pal["accent"])
                badge = 68
                by = y + (card_h - badge) // 2
                draw.rounded_rectangle([154, by, 154 + badge, by + badge], radius=18, fill=pal["accent2"])
                nb_font = load_font(FONT_BOLD, 36)
                nb = str(i + 1)
                nb_w = draw.textlength(nb, font=nb_font)
                draw.text((154 + (badge - nb_w) / 2, by + 14), nb, font=nb_font, fill=(12, 16, 24))
                b_font, b_lines, _ = fit_lines(draw, bullet, FONT_REG, 46, 28, 1500, 3)
                block_h = len(b_lines) * _line_height(b_font)
                draw_lines(draw, 266, y + (card_h - block_h) // 2, b_lines, b_font, pal["text"])

    elif kind == "recap_tools":
        font, lines, _ = fit_lines(draw, title, FONT_BOLD, 82, 54, 1680, 2)
        bottom = draw_lines(draw, 110, 168, lines, font, pal["text"])
        if subtitle:
            draw.text((114, bottom + 6), subtitle, font=load_font(FONT_REG, 40), fill=pal["accent2"])
            bottom += 54
        start_y = bottom + 26
        details = scene.get("chip_details") or [""] * len(bullets)
        rows = list(zip(bullets, details))[:5]
        gap = 10
        avail = 936 - start_y
        row_h = int((avail - gap * (len(rows) - 1)) / max(len(rows), 1))
        row_h = min(row_h, 108)
        for i, (name, detail) in enumerate(rows):
            y = start_y + i * (row_h + gap)
            draw.rounded_rectangle(
                [110, y, 1810, y + row_h], radius=20, fill=pal["panel"],
                outline=pal["outline"], width=2,
            )
            badge = 50
            by = y + (row_h - badge) // 2
            draw.rounded_rectangle([140, by, 140 + badge, by + badge], radius=14, fill=pal["accent"])
            nb_font = load_font(FONT_BOLD, 28)
            nb = str(i + 1)
            draw.text((140 + (badge - draw.textlength(nb, font=nb_font)) / 2, by + 10), nb,
                      font=nb_font, fill=(8, 14, 24))
            draw.text((224, y + 12), name, font=load_font(FONT_BOLD, 36), fill=pal["text"])
            if detail:
                draw.text((224, y + 56), detail, font=load_font(FONT_REG, 26), fill=pal["muted"])

    else:
        font, lines, _ = fit_lines(draw, title, FONT_BOLD, 82, 54, 1680, 2)
        bottom = draw_lines(draw, 110, 168, lines, font, pal["text"])
        if subtitle:
            sub_font, sub_lines, _ = fit_lines(draw, subtitle, FONT_REG, 48, 32, 1560, 2)
            draw_lines(draw, 114, bottom + 12, sub_lines, sub_font, pal["muted"])

    img.save(path)


# ---------------------------------------------------------------------------
# Voice synthesis and audio
# ---------------------------------------------------------------------------
def _run(cmd, **kwargs):
    return subprocess.run(cmd, capture_output=True, text=True, **kwargs)


def probe_duration(path):
    result = _run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", str(path),
    ])
    if result.returncode != 0:
        return 0.0
    try:
        return float(result.stdout.strip().splitlines()[-1])
    except Exception:
        return 0.0


def decode_pcm(path):
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
        capture_output=True,
    )
    if result.returncode != 0 or len(result.stdout) < 2:
        return b""
    pcm = result.stdout
    if len(pcm) % 2:
        pcm = pcm[:-1]
    return pcm


def _gtts_sync(text, tmp_path):
    gTTS(text=text, lang="en", slow=False).save(str(tmp_path))


async def synth_scene(text, path, logger=print, engine="auto"):
    """Return engine name: edge, gtts, or cached. Raises if both engines fail."""
    if path.exists() and path.stat().st_size > 1000 and probe_duration(path) > 0.4:
        return "cached"
    tmp = path.with_name(path.stem + ".part.mp3")
    last_error = "unknown error"

    if engine != "gtts" and edge_tts is not None:
        for attempt in range(3):
            try:
                if tmp.exists():
                    tmp.unlink()
                communicate = edge_tts.Communicate(text, VOICE, rate=VOICE_RATE)
                await asyncio.wait_for(communicate.save(str(tmp)), timeout=50)
                if tmp.exists() and tmp.stat().st_size > 1000 and probe_duration(tmp) > 0.4:
                    os.replace(tmp, path)
                    return "edge"
                last_error = "empty or invalid audio"
            except Exception as e:
                last_error = f"{type(e).__name__}: {str(e)[:120]}"
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                pass
            if attempt < 2:
                await asyncio.sleep(1.5 * (attempt + 1))
        logger(f"[WARN] Neural voice failed for one scene ({last_error}); trying gTTS fallback")

    for attempt in range(3):
        try:
            if tmp.exists():
                tmp.unlink()
            await asyncio.wait_for(asyncio.to_thread(_gtts_sync, text, tmp), timeout=40)
            if tmp.exists() and tmp.stat().st_size > 1000 and probe_duration(tmp) > 0.4:
                os.replace(tmp, path)
                return "gtts"
            last_error = "empty or invalid gTTS audio"
        except Exception as e:
            last_error = f"{type(e).__name__}: {str(e)[:120]}"
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass
        if attempt < 2:
            await asyncio.sleep(2 * (attempt + 1))
    raise RuntimeError(f"TTS failed for scene narration: {last_error}")


# ---------------------------------------------------------------------------
# Captions
# ---------------------------------------------------------------------------
def _caption_chunks(text, max_words=8, max_chars=58):
    words = text.split()
    chunks, current = [], []
    for word in words:
        trial = " ".join(current + [word])
        if current and (len(current) >= max_words or len(trial) > max_chars):
            chunks.append(" ".join(current))
            current = [word]
        else:
            current.append(word)
        if word and word[-1] in ".!?" and len(current) >= 5:
            chunks.append(" ".join(current))
            current = []
    if current:
        chunks.append(" ".join(current))
    return chunks


def _ass_time(seconds):
    cs = max(0, int(round(seconds * 100)))
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _srt_time(seconds):
    ms = max(0, int(round(seconds * 1000)))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_caption_cues(scenes, timings):
    cues = []
    for scene, timing in zip(scenes, timings):
        chunks = _caption_chunks(scene["narration"])
        if not chunks:
            continue
        weights = [max(1, len(chunk)) for chunk in chunks]
        total_weight = sum(weights)
        audio_start = timing["audio_start"]
        audio_len = max(0.2, timing["audio_duration"])
        elapsed = 0.0
        for chunk, weight in zip(chunks, weights):
            start = audio_start + audio_len * (elapsed / total_weight)
            elapsed += weight
            end = audio_start + audio_len * (elapsed / total_weight)
            if end - start >= 0.15:
                cues.append({"start": start, "end": end, "text": chunk})
    return cues


def write_captions(cues, work_dir):
    ass_path = work_dir / "captions.ass"
    srt_path = work_dir / "captions.srt"
    ass_header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 1280\n"
        "PlayResY: 720\n"
        "WrapStyle: 0\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Default,Arial,38,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,-1,0,0,0,100,100,0,0,"
        "1,3,1,2,110,110,34,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    ass_lines = []
    srt_blocks = []
    for n, cue in enumerate(cues, start=1):
        safe = cue["text"].replace("{", "(").replace("}", ")").replace("\\", "/")
        ass_lines.append(
            f"Dialogue: 0,{_ass_time(cue['start'])},{_ass_time(cue['end'])},Default,,0,0,0,,"
            f"{{\\fad(80,60)}}{safe}"
        )
        srt_blocks.append(
            f"{n}\n{_srt_time(cue['start'])} --> {_srt_time(cue['end'])}\n{cue['text']}\n"
        )
    ass_path.write_text(ass_header + "\n".join(ass_lines) + "\n", encoding="utf-8")
    srt_path.write_text("\n".join(srt_blocks), encoding="utf-8")
    return ass_path, srt_path


# ---------------------------------------------------------------------------
# Video assembly
# ---------------------------------------------------------------------------
def _scene_gap(scene, next_scene):
    if next_scene is None:
        return 0.9
    if next_scene.get("chapter_index") != scene.get("chapter_index"):
        return 0.65
    return 0.35


def _render_clip(slide_path, clip_path, frames, index):
    motion_in = index % 2 == 0
    if motion_in:
        zoom = f"min(1.0+0.055*on/{frames},1.055)"
    else:
        zoom = f"max(1.055-0.055*on/{frames},1.0)"
    vf = (
        f"zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={frames}:s={OUT_W}x{OUT_H}:fps={FPS},format=yuv420p"
    )
    result = _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(slide_path),
        "-vf", vf, "-frames:v", str(frames), "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", str(FPS),
        str(clip_path),
    ])
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg scene render failed: {result.stderr[-500:]}")


async def synthesize_voices(scenes, work, logger=print):
    """Synthesize every scene and keep one consistent voice across the video.

    If the neural engine fails on the first scene, stay on gTTS for the whole
    run; if engines end up mixed, redo the voiceover with gTTS so the video
    never switches voice mid-way.
    """
    voices = []
    force_engine = "auto"
    for i, scene in enumerate(scenes):
        voice_path = work / f"voice_{i:02d}.mp3"
        engine = await synth_scene(scene["narration"], voice_path, logger=logger, engine=force_engine)
        if i == 0 and engine == "gtts":
            force_engine = "gtts"
        voices.append((voice_path, engine))
    edge_count = sum(1 for _, eng in voices if eng == "edge")
    gtts_count = sum(1 for _, eng in voices if eng == "gtts")
    if edge_count and gtts_count:
        logger("[VOICE] Mixed TTS engines detected; redoing voiceover with gTTS for one consistent voice")
        voices = []
        for i, scene in enumerate(scenes):
            voice_path = work / f"voice_{i:02d}.mp3"
            try:
                voice_path.unlink()
            except OSError:
                pass
            engine = await synth_scene(scene["narration"], voice_path, logger=logger, engine="gtts")
            voices.append((voice_path, engine))
    return voices


async def generate_video(video_id, scenes, output_path, theme, logger=print, assets_dir=None):
    work = Path(assets_dir) if assets_dir else BASE_DIR / "daily_assets" / video_id
    work.mkdir(parents=True, exist_ok=True)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    raw_wav = work / "voice_master_raw.wav"
    timings = []
    engines = {"edge": 0, "gtts": 0, "cached": 0}
    total_frames = 0

    voices = await synthesize_voices(scenes, work, logger=logger)
    for _, engine in voices:
        engines[engine] = engines.get(engine, 0) + 1

    with wave.open(str(raw_wav), "wb") as wav_out:
        wav_out.setnchannels(1)
        wav_out.setsampwidth(2)
        wav_out.setframerate(SR)
        for i, scene in enumerate(scenes):
            pcm = decode_pcm(voices[i][0])
            if len(pcm) < 2 * SR // 4:
                raise RuntimeError(f"Scene {i} produced too little audio")
            audio_samples = len(pcm) // 2
            next_scene = scenes[i + 1] if i + 1 < len(scenes) else None
            gap = _scene_gap(scene, next_scene)
            frames = max(1, math.ceil((audio_samples + int(gap * SR)) / SAMPLES_PER_FRAME))
            scene_samples = frames * SAMPLES_PER_FRAME
            start_sample = total_frames * SAMPLES_PER_FRAME
            timings.append({
                "index": i,
                "start": start_sample / SR,
                "end": (start_sample + scene_samples) / SR,
                "audio_start": start_sample / SR,
                "audio_end": start_sample / SR + audio_samples / SR,
                "audio_duration": audio_samples / SR,
                "duration": scene_samples / SR,
                "frames": frames,
            })
            wav_out.writeframes(pcm)
            wav_out.writeframes(b"\x00\x00" * (scene_samples - audio_samples))
            total_frames += frames
    total_duration = total_frames * SAMPLES_PER_FRAME / SR
    logger(
        f"[VOICE] {engines.get('edge', 0)} neural, {engines.get('gtts', 0)} fallback, "
        f"{engines.get('cached', 0)} cached — {total_duration:.1f}s timeline"
    )

    cues = build_caption_cues(scenes, timings)
    ass_path, srt_path = write_captions(cues, work)

    clips = []
    for i, (scene, timing) in enumerate(zip(scenes, timings)):
        slide_path = work / f"slide_{i:02d}.png"
        clip_path = work / f"clip_{i:02d}.mp4"
        make_slide(scene, theme, slide_path, index=i, total=len(scenes))
        _render_clip(slide_path, clip_path, timing["frames"], i)
        clips.append(clip_path)
        if (i + 1) % 4 == 0 or i + 1 == len(scenes):
            logger(f"[VIDEO] Rendered scene {i + 1}/{len(scenes)}")

    concat_txt = work / "concat.txt"
    concat_txt.write_text(
        "".join(f"file '{clip.resolve().as_posix()}'\n" for clip in clips), encoding="utf-8"
    )
    video_only = work / "video_only.mp4"
    result = _run([
        "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
        "-i", str(concat_txt), "-c", "copy", str(video_only),
    ])
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg concat failed: {result.stderr[-500:]}")

    pal = PALETTES.get(theme, PALETTES["ai_productivity"])
    hex_color = lambda rgb: f"0x{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"
    track_hex = hex_color((18, 28, 46))
    accent_hex = hex_color(pal["accent"])
    filter_complex = (
        f"[0:v][2:v]overlay=0:H-h:shortest=1[p0];"
        f"[p0][3:v]overlay=x='-W+W*t/{total_duration:.6f}':y=H-h:format=auto[p1];"
        f"[p1]subtitles=captions.ass[v];"
        f"[1:a]{AUDIO_FILTER}[a]"
    )
    result = _run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(video_only), "-i", str(raw_wav),
        "-f", "lavfi", "-i", f"color=c={track_hex}:s={OUT_W}x10:r={FPS}:d={total_duration:.3f}",
        "-f", "lavfi", "-i", f"color=c={accent_hex}:s={OUT_W}x10:r={FPS}:d={total_duration:.3f}",
        "-filter_complex", filter_complex,
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-ar", str(SR),
        "-t", f"{total_duration:.3f}", "-movflags", "+faststart",
        str(output_path.resolve()),
    ], cwd=str(work))
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg final mux failed: {result.stderr[-800:]}")

    return {
        "duration": total_duration,
        "timings": timings,
        "ass_path": ass_path,
        "srt_path": srt_path,
        "voice": engines,
        "work_dir": work,
        "caption_count": len(cues),
    }


# ---------------------------------------------------------------------------
# Thumbnail (1280x720, 3 elements: label pill, huge hook, accent bar)
# ---------------------------------------------------------------------------
def _fit_thumb_hook(draw, hook, max_width=1160, max_height=345):
    for size in range(236, 95, -6):
        font = load_font(FONT_THUMB, size)
        lines = wrap_text(draw, hook, font, max_width)
        line_h = _line_height(font, 1.02)
        if len(lines) <= 2 and all(draw.textlength(l, font=font) <= max_width for l in lines):
            if len(lines) * line_h <= max_height:
                return font, lines, line_h
    font = load_font(FONT_THUMB, 96)
    return font, wrap_text(draw, hook, font, max_width, max_lines=2), _line_height(font, 1.02)


def create_thumbnail(title, hook, theme, output_path):
    pal = PALETTES.get(theme, PALETTES["ai_productivity"])
    img, _ = _make_background(theme, OUT_W, OUT_H)
    draw = ImageDraw.Draw(img)

    # 1. Topic label pill
    label_font = load_font(FONT_BOLD, 30)
    draw_pill(draw, 52, 44, pal["label"], label_font, pal["accent"], (8, 14, 24), pad_x=20, pad_y=9)

    # 2. Huge hook text, kept in the upper portion (never bottom 25%)
    font, lines, line_h = _fit_thumb_hook(draw, hook)
    block_h = len(lines) * line_h
    top = 138 + max(0, (360 - block_h) // 2)
    text_color = (255, 255, 255)
    stroke = max(8, getattr(font, "size", 120) // 17)

    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    for i, line in enumerate(lines):
        lw = sdraw.textlength(line, font=font)
        sdraw.text(
            ((OUT_W - lw) / 2 + 8, top + i * line_h + 12), line, font=font,
            fill=(0, 0, 0, 190), stroke_width=stroke, stroke_fill=(0, 0, 0, 190),
        )
    shadow = shadow.filter(ImageFilter.GaussianBlur(7))
    img = Image.alpha_composite(img.convert("RGBA"), shadow).convert("RGB")
    draw = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        lw = draw.textlength(line, font=font)
        draw.text(
            ((OUT_W - lw) / 2, top + i * line_h), line, font=font, fill=text_color,
            stroke_width=stroke, stroke_fill=(6, 10, 20),
        )

    # 3. Thick accent bar under the hook (stays above y=536)
    bar_y = min(top + block_h + 18, 520)
    bar_w = 420
    draw.rounded_rectangle(
        [(OUT_W - bar_w) // 2, bar_y, (OUT_W + bar_w) // 2, bar_y + 16],
        radius=8, fill=pal["accent2"],
    )
    img.save(output_path)
    return output_path
