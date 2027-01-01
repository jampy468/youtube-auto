"""Fast unit tests for the content, script, metadata, evolution and media helpers.

These tests avoid network calls, TTS and ffmpeg; full video rendering is
verified separately with a local end-to-end dry run.
"""
import json
import os
import random
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
_TMP = Path(tempfile.mkdtemp(prefix="ytauto_tests_"))
os.environ.setdefault("YTAUTO_CONTENT_DIR", str(_TMP / "content"))
os.environ.setdefault("YTAUTO_ASSETS_DIR", str(_TMP / "assets"))
os.environ.setdefault("YTAUTO_KNOWLEDGE_DIR", str(_TMP / "knowledge"))

import channel_branding as cb  # noqa: E402
import content_library as cl  # noqa: E402
import daily_automation as da  # noqa: E402
import evolve  # noqa: E402
import media_engine as me  # noqa: E402
import script_engine as se  # noqa: E402
import youtube_uploader as yt  # noqa: E402


def _fake_timings(scenes, scene_seconds=19.5):
    timings, t = [], 0.0
    for i, _ in enumerate(scenes):
        timings.append({
            "index": i,
            "start": t,
            "end": t + scene_seconds,
            "audio_start": t,
            "audio_end": t + scene_seconds - 0.4,
            "audio_duration": scene_seconds - 0.4,
            "duration": scene_seconds,
            "frames": 585,
        })
        t += scene_seconds
    return timings


def test_base_library_and_scene_contract():
    assert len(cl.DAILY_TOPICS) == 5
    for theme in cl.DAILY_TOPICS:
        assert theme["format"] == 2
        assert len(theme["titles"]) == len(theme["hooks"]) == 4
        for title, hook in zip(theme["titles"], theme["hooks"]):
            assert cl.is_valid_pair(title, hook), (theme["theme"], title, hook)
        scenes = se.build_scenes(theme, theme["titles"][0], theme["hooks"][0])
        assert len(scenes) == 24
        assert [s["index"] for s in scenes] == list(range(24))
        assert sum(1 for s in scenes if s["kind"] == "tool_intro") == 5
        assert all(s["narration"].strip() for s in scenes)
        words = sum(len(s["narration"].split()) for s in scenes)
        assert 1050 <= words <= 1300
        spans = se.chapter_spans(scenes, _fake_timings(scenes))
        assert len(spans) == 9
        assert spans[0]["title"] == "Intro" and spans[0]["start"] == 0.0


@pytest.mark.parametrize("title", [
    "Make $5K/Month With These AI Tools (2026)",
    "Stop Paying For Junior Dev Salaries - AI Does It Free",
    "6 AI Tools That Feel Like Cheating (2026)",
    "Create Viral Content Free With These AI Tools",
    "Why AI Is Destroying Jobs Forever",
    "This AI Tool Replaces Your Whole Team",
    "The Secret AI Hack Nobody Tells You",
    "10x Your Income With AI, Guaranteed",
    "Too short",
    "This title is deliberately far too long to ever fit on YouTube without truncation",
])
def test_title_validator_rejects_misleading_or_bad_length(title):
    assert cl.is_valid_title(title) is False


@pytest.mark.parametrize("hook", ["$10K", "FREE MONEY NOW", "ONE", "THIS HOOK IS FAR TOO LONG", "CHEAT CODE"])
def test_hook_validator_rejects_bad_hooks(hook):
    assert cl.is_valid_hook(hook) is False


def test_metadata_is_honest_and_chaptered():
    theme = cl.DAILY_TOPICS[0]
    scenes = se.build_scenes(theme, theme["titles"][0], theme["hooks"][0])
    timings = _fake_timings(scenes, scene_seconds=17.0)
    meta = da.generate_metadata(theme["titles"][0], theme, theme["hooks"][0], scenes, timings)
    assert meta["title"] == theme["titles"][0]
    assert meta["privacyStatus"] == "private"
    assert meta["publishAt"].endswith("Z")
    assert meta["publishAt"] > datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    assert meta["hook"] == theme["hooks"][0]
    lines = meta["description"].splitlines()
    assert lines[0] == da.THEME_SEO[theme["theme"]]["lead"]
    assert len(lines[0]) <= 150
    assert meta["chapters"][0]["time"] == "0:00"
    assert len(meta["chapters"]) >= 3
    for prev, cur in zip(meta["chapters"], meta["chapters"][1:]):
        assert cur["start"] - prev["start"] >= 10
    for chapter in meta["chapters"]:
        assert f"{chapter['time']} {chapter['title']}" in lines
    assert 5 <= len(meta["tags"]) <= 10
    hashtags = [word for word in meta["description"].split() if word.startswith("#")]
    assert 3 <= len(hashtags) <= 5
    for banned in ("$", "guarantee", "get rich", "passive income"):
        assert banned not in meta["description"].lower()


def test_pick_daily_topic_rotates_and_accepts_only_format2_evolved(tmp_path, monkeypatch):
    evolved = tmp_path / "evolved_topics.json"
    evolved.write_text(json.dumps({
        "version": 9,
        "topics": [
            {
                "theme": "ai_productivity",
                "format": 2,
                "titles": ["How to Save Time at Work With AI (Honest Guide)"],
                "hooks": ["SAVE HOURS"],
            },
            {
                "theme": "ai_productivity",
                "format": 2,
                "titles": ["Make $9K/Month With AI Today Guaranteed"],
                "hooks": ["$9K"],
            },
            {
                "theme": "ai_productivity",
                "titles": ["Legacy entry without format marker"],
                "hooks": ["OLD HOOK"],
                "scenes_template": [],
            },
        ],
    }), encoding="utf-8")
    monkeypatch.setattr(da, "EVOLVED_FILE", evolved)

    loaded = da.load_evolved_topics()
    assert len(loaded) == 1
    assert loaded[0]["titles"] == ["How to Save Time at Work With AI (Honest Guide)"]

    picked = set()
    for day in range(len(cl.DAILY_TOPICS)):
        theme, title, hook, origin = da.pick_daily_topic({"day_count": day, "used_titles": [], "videos_created": []})
        assert theme["theme"] == cl.DAILY_TOPICS[day]["theme"]
        assert cl.is_valid_pair(title, hook)
        picked.add(theme["theme"])
    assert len(picked) == 5

    # Repeated runs on ai_productivity cover all four base pairs and the evolved one
    # before any title is repeated.
    seen, origins = [], []
    for prior in range(5):
        state = {
            "day_count": 0,
            "used_titles": seen,
            "videos_created": [{"theme": "ai_productivity"}] * prior,
        }
        _, title, _, origin = da.pick_daily_topic(state)
        seen.append(title)
        origins.append(origin)
    assert len(set(seen)) == 5
    assert origins.count("base") == 4 and origins.count("evolved") == 1


def test_evolution_cleaning_and_heuristics():
    base = {t["theme"]: t for t in cl.DAILY_TOPICS}
    raw = [
        {"theme": "ai_money", "titles": ["Old $10K title"], "hooks": ["$10K"], "scenes_template": []},
        {"theme": "unknown", "format": 2, "titles": ["An Honest Look at AI Tools for Coding"], "hooks": ["CODE WITH AI"]},
        {
            "theme": "ai_coding",
            "format": 2,
            "titles": ["An Honest Look at AI Tools for Coding", "short"],
            "hooks": ["CODE WITH AI", "TEST IT ALL"],
        },
    ]
    cleaned = evolve.clean_evolved(raw, base)
    assert len(cleaned) == 1
    assert cleaned[0]["titles"] == ["An Honest Look at AI Tools for Coding"]
    assert cleaned[0]["hooks"] == ["CODE WITH AI"]

    for theme in cl.DAILY_TOPICS:
        variants = evolve.heuristic_variants(theme, random.Random("test-seed"), count=3)
        assert len(variants) == 3, theme["theme"]
        assert len({v["title"] for v in variants}) == 3
        for variant in variants:
            assert cl.is_valid_pair(variant["title"], variant["hook"])
        blocked = {v["title"] for v in variants}
        more = evolve.heuristic_variants(theme, random.Random("test-seed"), count=3, exclude=blocked)
        assert all(v["title"] not in blocked for v in more)
        assert all(cl.is_valid_pair(v["title"], v["hook"]) for v in more)


def test_caption_generation_and_escaping(tmp_path):
    text = "First {brace} sentence with a backslash \\ inside. And a second sentence for good measure!"
    chunks = me._caption_chunks(text)
    assert chunks and all(len(c) <= 60 for c in chunks)
    timings = [{
        "index": 0, "start": 0.0, "end": 4.0, "audio_start": 0.5,
        "audio_end": 3.5, "audio_duration": 3.0, "duration": 4.0, "frames": 120,
    }]
    cues = me.build_caption_cues([{"narration": text}], timings)
    assert cues and cues[0]["start"] >= 0.5 and cues[-1]["end"] <= 3.5 + 1e-6
    ass_path, srt_path = me.write_captions(cues, tmp_path)
    ass_text = ass_path.read_text(encoding="utf-8")
    srt_text = srt_path.read_text(encoding="utf-8")
    assert "Dialogue: 0," in ass_text and "PlayResX: 1280" in ass_text
    import re
    events = ass_text.split("[Events]")[1]
    dialogues = [line for line in events.splitlines() if line.startswith("Dialogue:")]
    assert dialogues
    for line in dialogues:
        plain = re.sub(r"\{[^}]*\}", "", line.split(",", 9)[-1])
        assert "{" not in plain and "}" not in plain and "\\" not in plain
    assert "00:00:" in srt_text and "-->" in srt_text
    assert "{brace}" in srt_text
    assert me._srt_time(61.234) == "00:01:01,234"
    assert me._ass_time(61.23) == "0:01:01.23"
    assert se.format_timestamp(0) == "0:00" and se.format_timestamp(3661) == "1:01:01"


def test_synthesize_voices_keeps_one_consistent_engine(tmp_path, monkeypatch):
    import asyncio

    scenes = [{"narration": f"scene {i}"} for i in range(3)]
    calls = []

    def make_fake(fail_text):
        async def fake_synth(text, path, logger=print, engine="auto"):
            calls.append(engine)
            if engine == "gtts":
                return "gtts"
            return "gtts" if text == fail_text else "edge"
        return fake_synth

    # First scene falls back: every later scene is forced to gTTS, no retries.
    calls.clear()
    monkeypatch.setattr(me, "synth_scene", make_fake("scene 0"))
    voices = asyncio.run(me.synthesize_voices(scenes, tmp_path))
    assert calls == ["auto", "gtts", "gtts"]
    assert [eng for _, eng in voices] == ["gtts", "gtts", "gtts"]

    # A mid-run failure redoes the whole voiceover with gTTS so voices never mix.
    calls.clear()
    monkeypatch.setattr(me, "synth_scene", make_fake("scene 1"))
    voices = asyncio.run(me.synthesize_voices(scenes, tmp_path / "mixed"))
    assert calls == ["auto", "auto", "auto", "gtts", "gtts", "gtts"]
    assert [eng for _, eng in voices] == ["gtts", "gtts", "gtts"]


def test_slides_and_thumbnails_render_for_every_theme(tmp_path):
    scenes = se.build_scenes(cl.DAILY_TOPICS[0], cl.DAILY_TOPICS[0]["titles"][0], cl.DAILY_TOPICS[0]["hooks"][0])
    kinds = {}
    for scene in scenes:
        kinds.setdefault(scene["kind"], scene)
    assert {"opener", "bullets", "tool_intro", "steps", "caveat", "recap_tools"} <= set(kinds)
    for kind, scene in kinds.items():
        out = tmp_path / f"{kind}.png"
        me.make_slide(scene, cl.DAILY_TOPICS[0]["theme"], out)
        assert out.exists() and out.stat().st_size > 20_000
        from PIL import Image
        with Image.open(out) as image:
            assert image.size == (1920, 1080)

    for theme in cl.DAILY_TOPICS:
        out = tmp_path / f"thumb_{theme['theme']}.png"
        me.create_thumbnail(theme["titles"][0], theme["hooks"][0], theme["theme"], out)
        from PIL import Image
        with Image.open(out) as image:
            assert image.size == (1280, 720)
            assert image.convert("RGB").getextrema() != ((0, 0), (0, 0), (0, 0))


def test_next_publish_at_rolls_forward_and_skips_taken_dates():
    now = datetime(2027, 1, 1, 14, 30, tzinfo=timezone.utc)
    assert da.next_publish_at(now=now, publish_utc="15:00") == "2027-01-02T15:00:00Z"
    now = datetime(2027, 1, 1, 2, 0, tzinfo=timezone.utc)
    assert da.next_publish_at(now=now, publish_utc="15:00") == "2027-01-01T15:00:00Z"
    taken = ["2027-01-01T15:00:00Z", "2027-01-02T15:00:00Z"]
    assert da.next_publish_at(now=now, taken=taken, publish_utc="15:00") == "2027-01-03T15:00:00Z"


def test_future_publish_dates_ignores_past_and_missing():
    now = datetime(2027, 1, 1, 2, 0, tzinfo=timezone.utc)
    state = {"videos_created": [
        {"youtube_id": "a"},
        {"publish_at": None},
        {"publish_at": "2026-12-31T15:00:00Z"},
        {"publish_at": "2027-01-02T15:00:00Z"},
    ]}
    assert da.future_publish_dates(state, now=now) == ["2027-01-02T15:00:00Z"]


def test_upload_body_uses_scheduled_publish():
    meta = {"title": "T", "description": "D", "tags": ["a"], "categoryId": "28",
            "privacyStatus": "public", "publishAt": "2027-01-02T15:00:00Z"}
    body = yt.build_video_body(meta)
    assert body["status"]["publishAt"] == "2027-01-02T15:00:00Z"
    assert body["status"]["privacyStatus"] == "private"
    plain = yt.build_video_body({"title": "T"})
    assert "publishAt" not in plain["status"]


def test_channel_branding_assets_meet_youtube_limits(tmp_path):
    from PIL import Image

    assets = cb.generate_assets(tmp_path)
    with Image.open(assets["banner"]) as banner:
        assert banner.size == (2560, 1440)  # 16:9, >= 2048x1152
        assert banner.format == "PNG"
    assert Path(assets["banner"]).stat().st_size <= 6 * 1024 * 1024
    with Image.open(assets["avatar"]) as avatar:
        assert avatar.size == (800, 800)
    with Image.open(assets["watermark"]) as watermark:
        assert watermark.size == (150, 150)  # within 150..1920 px
        assert watermark.mode == "RGBA"
    assert Path(assets["watermark"]).stat().st_size <= 1024 * 1024
    assert 0 < len(cb.DESCRIPTION) <= 1000
    assert 0 < len(cb.KEYWORDS) <= 500
