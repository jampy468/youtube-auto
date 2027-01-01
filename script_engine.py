#!/usr/bin/env python3
"""Turn a format-2 theme into a 24-scene long-form video script.

Scene order:
  0-2   cold open (problem, promise, roadmap)
  3-17  five tools x (intro, 3 steps, honest limit)
  18-19 workflow scenes
  20-21 common mistakes
  22-23 recap + subscribe CTA

Each scene carries everything the renderer needs: slide text, narration,
bullets, chapter tag and layout kind. Timings are added later from the audio.
"""
import re

EXPECTED_TOOLS = 5


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]


def _shorten(text, limit=150):
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(",;:")
    return cut + "..."


def _bullets_from(narration, limit=3):
    """Use the last few full sentences so bullets carry the concrete actions."""
    sentences = _sentences(narration)
    if len(sentences) > limit:
        sentences = sentences[-limit:]
    return [_shorten(s) for s in sentences]


def _scene(index, kind, tag, chapter_index, chapter_title, title, subtitle,
           narration, callout, bullets=None, **extra):
    scene = {
        "index": index,
        "kind": kind,
        "tag": tag,
        "chapter_index": chapter_index,
        "chapter_title": chapter_title,
        "title": title,
        "subtitle": subtitle,
        "narration": narration,
        "callout": callout,
        "bullets": bullets or [],
    }
    scene.update(extra)
    return scene


def build_scenes(theme, title=None, hook=None):
    """Build the ordered scene list for one format-2 theme.

    `title` is the selected video title (kept for metadata / callers);
    `hook` is the matching thumbnail hook shown as the opening badge.
    """
    if theme.get("format") != 2:
        raise ValueError(f"Theme {theme.get('theme')!r} is not format 2")
    tools = theme.get("tools", [])
    if len(tools) != EXPECTED_TOOLS:
        raise ValueError(f"Expected {EXPECTED_TOOLS} tools, got {len(tools)}")

    openers = theme.get("openers", [])
    workflow = theme.get("workflow", [])
    mistakes = theme.get("mistakes", [])
    recap = theme.get("recap", [])
    if len(openers) < 3 or len(workflow) != 2 or len(mistakes) != 2 or len(recap) != 2:
        raise ValueError(f"Theme {theme.get('theme')!r} has an incomplete scene layout")

    label = theme.get("label", "AI GUIDE")
    opener_hook = hook or theme.get("hooks", ["HONEST GUIDE"])[0]
    scenes = []

    # 0-2 cold open
    for i, opener in enumerate(openers[:3]):
        if i == 0:
            scenes.append(_scene(
                len(scenes), "opener", "INTRO", 0, "Intro",
                opener["title"], opener["subtitle"], opener["narration"],
                opener_hook,
            ))
        else:
            scenes.append(_scene(
                len(scenes), "bullets", "INTRO", 0, "Intro",
                opener["title"], opener["subtitle"], opener["narration"],
                "INTRO",
                bullets=_bullets_from(opener["narration"]),
            ))

    # 3-17 five tools, three scenes each
    for t_index, tool in enumerate(tools):
        chapter_index = 1 + t_index
        tag = f"TOOL {t_index + 1} OF 5"
        chapter_title = f"{t_index + 1}. {tool['name']}: {_shorten(tool['tagline'], 52)}"
        bullets = list(tool.get("steps", []))[:3]
        if len(bullets) != 3:
            raise ValueError(f"Tool {tool.get('name')!r} must have 3 steps")

        scenes.append(_scene(
            len(scenes), "tool_intro", tag, chapter_index, chapter_title,
            tool["name"], tool["tagline"], tool["intro"],
            f"{t_index + 1:02d}", tool_number=t_index + 1,
        ))
        scenes.append(_scene(
            len(scenes), "steps", tag, chapter_index, chapter_title,
            f"How to Use {tool['name']}", "Three practical steps",
            tool["steps_narration"], "3 STEPS", bullets=bullets,
            tool_number=t_index + 1,
        ))
        scenes.append(_scene(
            len(scenes), "caveat", tag, chapter_index, chapter_title,
            "The Honest Limit", tool["caveat"], tool["caveat_narration"],
            "WATCH OUT", tool_number=t_index + 1,
        ))

    # 18-19 workflow
    for item in workflow:
        scenes.append(_scene(
            len(scenes), "bullets", "WORKFLOW", 6, "Workflow", item["title"],
            item["subtitle"], item["narration"], "WORKFLOW",
            bullets=_bullets_from(item["narration"]),
        ))

    # 20-21 mistakes
    for item in mistakes:
        scenes.append(_scene(
            len(scenes), "bullets", "COMMON MISTAKES", 7, "Common Mistakes",
            item["title"], item["subtitle"], item["narration"], "FIX THIS",
            bullets=_bullets_from(item["narration"]),
        ))

    # 22-23 recap + CTA
    chips = [tool["name"] for tool in tools]
    details = [tool["tagline"] for tool in tools]
    scenes.append(_scene(
        len(scenes), "recap_tools", "RECAP", 8, "Recap & Next Step",
        recap[0]["title"], recap[0]["subtitle"], recap[0]["narration"],
        "5 TOOLS, 1 SYSTEM", bullets=chips, chip_details=details,
    ))
    cta = recap[1]
    scenes.append(_scene(
        len(scenes), "bullets", "RECAP", 8, "Recap & Next Step",
        cta["title"], cta["subtitle"], cta["narration"], "NEXT STEP",
        bullets=_bullets_from(cta["narration"]),
    ))

    for expected, scene in enumerate(scenes):
        scene["index"] = expected
        scene["topic_label"] = label
        if not scene["narration"].strip():
            raise ValueError(f"Scene {expected} has empty narration")
    return scenes


def chapter_spans(scenes, timings):
    """Return [{index, title, start, end, scene_index}] from timed scenes."""
    spans = []
    for scene, timing in zip(scenes, timings):
        if not spans or spans[-1]["index"] != scene["chapter_index"]:
            spans.append({
                "index": scene["chapter_index"],
                "title": scene["chapter_title"],
                "start": timing["start"],
                "end": timing["end"],
                "scene_index": scene["index"],
            })
        else:
            spans[-1]["end"] = timing["end"]
    return spans


def format_timestamp(seconds):
    total = max(0, int(round(seconds)))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


if __name__ == "__main__":
    import content_library as cl

    for t in cl.DAILY_TOPICS:
        built = build_scenes(t, t["titles"][0], t["hooks"][0])
        words = sum(len(s["narration"].split()) for s in built)
        print(f"{t['theme']}: {len(built)} scenes, {words} words")
