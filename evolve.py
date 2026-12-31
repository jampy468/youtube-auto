#!/usr/bin/env python3
"""
AUTONOMOUS EVOLUTION LOOP (weekly self-improvement)

1. Reads persistent run history (knowledge/state.json).
2. Pulls YouTube stats for uploaded videos (views/likes/comments).
3. Scores themes by real engagement.
4. Mutates the topic library:
   - creates fresh title/hook variants for top themes using proven hook formulas,
   - keeps a capped per-theme library (newest 2 evolved variants),
   - optionally asks Gemini (if GEMINI_API_KEY is set) for extra angles.
5. Appends a human-readable entry to knowledge/evolution_log.md.

Run weekly via .github/workflows/evolve.yml; results are committed back to the repo.
"""
import json
import os
import random
import re
from datetime import datetime
from pathlib import Path

from daily_automation import DAILY_TOPICS

BASE_DIR = Path(__file__).parent
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
STATE_FILE = KNOWLEDGE_DIR / "state.json"
EVOLVED_FILE = KNOWLEDGE_DIR / "evolved_topics.json"
LOG_FILE = KNOWLEDGE_DIR / "evolution_log.md"

MAX_VARIANTS_PER_THEME = 2
GEMINI_MODEL = os.environ.get("GEMINI_MODEL") or "gemini-flash-latest"

# Hook formulas (Kallaway-style, adapted from viral-hook-generator)
TITLE_FORMULAS = [
    ("contrarian", "Why Most {topic} Advice Is Wrong (Do This Instead)"),
    ("benefit", "{benefit} With These AI Tools (No Experience Needed)"),
    ("transformation", "I Replaced {cost} With Free AI Apps"),
    ("howto", "How To {goal} In {time} Using AI"),
    ("warning", "Stop Paying For {cost} - AI Does It Free"),
    ("list", "{n} AI Tools That Feel Like Cheating (2026)"),
]

# Theme-specific fill values + thumbnail hook pool
THEME_ANGLES = {
    "ai_productivity": {
        "topic": "AI Productivity",
        "benefit": "Save 20 Hours A Week",
        "cost": "$500/Month",
        "goal": "Automate Your Workflow",
        "time": "10 Minutes",
        "hooks": ["20 HRS", "10 MIN", "FREE", "AUTOMATE"],
    },
    "ai_money": {
        "topic": "AI Side Hustles",
        "benefit": "Make $1K/Month",
        "cost": "Expensive Freelancers",
        "goal": "Launch A Faceless Channel",
        "time": "One Weekend",
        "hooks": ["$1K/MO", "FREE", "FACELESS", "1 WEEKEND"],
    },
    "ai_research": {
        "topic": "AI Research",
        "benefit": "Research 10x Faster",
        "cost": "Research Assistants",
        "goal": "Read 50 Papers In An Hour",
        "time": "3 Minutes",
        "hooks": ["10X", "3 MIN", "FREE", "50 PAPERS"],
    },
    "ai_coding": {
        "topic": "AI Coding",
        "benefit": "Ship Apps 10x Faster",
        "cost": "Junior Dev Salaries",
        "goal": "Build An App From A Prompt",
        "time": "30 Minutes",
        "hooks": ["10X", "30 MIN", "PROMPT", "NO CODE"],
    },
    "ai_creative": {
        "topic": "AI Creative",
        "benefit": "Create Viral Content Free",
        "cost": "Design Agencies",
        "goal": "Generate 100 Thumbnails",
        "time": "10 Minutes",
        "hooks": ["VIRAL", "100 FREE", "10 MIN", "NO AGENCY"],
    },
}


def log(msg):
    print(f"[EVOLVE] {msg}")


def load_json(path, default):
    if Path(path).exists():
        try:
            return json.loads(Path(path).read_text(encoding="utf-8"))
        except Exception as e:
            log(f"Could not read {path}: {e}")
    return default


def save_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def fetch_youtube_stats(video_ids):
    """Return {video_id: {views, likes, comments}} or {} if unavailable."""
    ids = [v for v in video_ids if v]
    if not ids:
        return {}
    try:
        from youtube_uploader import get_authenticated_service
        service = get_authenticated_service()
        stats = {}
        for i in range(0, len(ids), 50):
            chunk = ids[i:i + 50]
            resp = service.videos().list(part="statistics", id=",".join(chunk)).execute()
            for item in resp.get("items", []):
                s = item.get("statistics", {})
                stats[item["id"]] = {
                    "views": int(s.get("viewCount", 0)),
                    "likes": int(s.get("likeCount", 0)),
                    "comments": int(s.get("commentCount", 0)),
                }
        log(f"Fetched stats for {len(stats)} video(s)")
        return stats
    except Exception as e:
        log(f"YouTube stats unavailable (heuristic mode): {str(e)[:150]}")
        return {}


def score_themes(state, stats):
    """Aggregate engagement per theme from uploaded videos."""
    scores = {}
    for v in state.get("videos_created", []):
        theme = v.get("theme")
        vid = v.get("youtube_id")
        if not theme or not vid or vid not in stats:
            continue
        s = stats[vid]
        engagement = s["views"] + 5 * s["likes"] + 20 * s["comments"]
        entry = scores.setdefault(
            theme, {"total": 0, "videos": 0, "avg_engagement": 0.0, "top_titles": []}
        )
        entry["total"] += engagement
        entry["videos"] += 1
        entry["top_titles"].append(v.get("title", ""))
    for entry in scores.values():
        entry["avg_engagement"] = round(entry["total"] / max(entry["videos"], 1), 2)
        entry["top_titles"] = entry["top_titles"][:3]
    return scores


def heuristic_variants(theme, rng, count=3):
    """Generate its title/hook variants from hook formulas."""
    angles = THEME_ANGLES.get(theme)
    if not angles:
        return []
    formulas = rng.sample(TITLE_FORMULAS, min(count, len(TITLE_FORMULAS)))
    out = []
    for name, template in formulas:
        title = template.format(
            n=rng.randint(3, 7),
            topic=angles["topic"],
            benefit=angles["benefit"],
            cost=angles["cost"],
            goal=angles["goal"],
            time=angles["time"],
        )
        out.append({"title": title, "hook": rng.choice(angles["hooks"]), "formula": name})
    return out


def gemini_variants(theme, top_titles):
    """Optional: ask Gemini (free tier) for fresh title/hook angles. Returns None on any failure."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    try:
        import requests
        angles = THEME_ANGLES.get(theme, {})
        prompt = (
            f"Generate 3 YouTube Shorts titles and thumbnail hooks about {angles.get('topic', theme)}. "
            f"Past high-performing titles: {top_titles}. "
            "Each title must be under 85 characters and each hook under 14 characters. "
            'Return ONLY a JSON array like [{"title": "...", "hook": "..."}].'
        )
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{GEMINI_MODEL}:generateContent?key={api_key}"
        )
        resp = requests.post(
            url,
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=30,
        )
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
        match = re.search(r"\[.*\]", text, re.DOTALL)
        items = json.loads(match.group(0) if match else text)
        out = []
        for item in items:
            title = str(item.get("title", "")).strip()
            hook = str(item.get("hook", "")).strip()
            if 0 < len(title) <= 95 and 0 < len(hook) <= 16:
                out.append({"title": title, "hook": hook, "formula": "gemini"})
        if not out:
            return None
        log(f"Gemini proposed {len(out)} variant(s) for {theme}")
        return out[:3]
    except Exception as e:
        log(f"Gemini unavailable (falling back to heuristics): {str(e)[:150]}")
        return None


def evolve():
    today = datetime.now().date().isoformat()
    week_seed = datetime.now().strftime("%Y-%W")
    rng = random.Random(week_seed)

    state = load_json(STATE_FILE, {"videos_created": []})
    existing = load_json(EVOLVED_FILE, {"version": 0, "topics": [], "theme_scores": {}})
    base_by_theme = {t["theme"]: t for t in DAILY_TOPICS}

    stats = fetch_youtube_stats(
        [v.get("youtube_id") for v in state.get("videos_created", [])]
    )
    scores = score_themes(state, stats)

    # Rank themes by measured engagement; unscored themes keep a rotating order.
    themes = list(base_by_theme.keys())
    ranked = sorted(
        themes,
        key=lambda th: (
            -scores.get(th, {}).get("avg_engagement", 0),
            rng.random(),
        ),
    )

    topics = [
        t for t in existing.get("topics", [])
        if t.get("theme") in base_by_theme and t.get("titles") and t.get("scenes_template")
    ]

    added = []
    for theme in ranked:
        base = base_by_theme[theme]
        variants = gemini_variants(theme, scores.get(theme, {}).get("top_titles", []))
        if not variants:
            variants = heuristic_variants(theme, rng)
        if not variants:
            continue
        titles = [v["title"] for v in variants]
        hooks = [v["hook"] for v in variants] + list(base.get("hooks", []))
        new_topic = {
            "theme": theme,
            "titles": list(dict.fromkeys(titles))[:3],
            "hooks": list(dict.fromkeys(hooks))[:5],
            "scenes_template": base["scenes_template"],
            "tools_pool": base.get("tools_pool", []),
            "origin": "evolved",
            "created": today,
            "formula": [v["formula"] for v in variants],
        }
        same_theme = [t for t in topics if t["theme"] == theme and t.get("created") != today]
        same_theme.sort(key=lambda t: t.get("created", ""), reverse=True)
        topics = [t for t in topics if t["theme"] != theme]
        topics.extend(same_theme[: MAX_VARIANTS_PER_THEME - 1] + [new_topic])
        added.append((theme, new_topic["titles"]))

    topics.sort(key=lambda t: (ranked.index(t["theme"]) if t["theme"] in ranked else 99, t.get("created", "")), reverse=False)

    version = int(existing.get("version", 0)) + 1
    save_json(
        EVOLVED_FILE,
        {
            "version": version,
            "updated": datetime.now().isoformat(timespec="seconds"),
            "theme_scores": scores,
            "topics": topics,
        },
    )

    # Append human-readable changelog
    lines = [f"## {today} - evolution v{version}", ""]
    if scores:
        ranking = ", ".join(
            f"{th} ({scores[th]['avg_engagement']} avg)" for th in ranked if th in scores
        )
        lines.append(f"- **Theme ranking (YouTube stats):** {ranking}")
    else:
        lines.append("- **Theme ranking:** no YouTube stats yet (heuristic/rotating mode)")
    for theme, titles in added:
        lines.append(f"- **{theme}:** +{len(titles)} titles ({'; '.join(titles)})")
    lines.append(
        f"- **Library:** {len(base_by_theme)} base + {len(topics)} evolved = "
        f"{len(base_by_theme) + len(topics)} topics"
    )
    lines.append("")
    header = "# Evolution Log\n\nAutonomous weekly changes to the content strategy.\n\n"
    if not LOG_FILE.exists():
        LOG_FILE.write_text(header, encoding="utf-8")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    log(f"Evolution v{version} complete: {len(topics)} evolved topics")
    for theme, titles in added:
        log(f"  + {theme}: {len(titles)} titles")


if __name__ == "__main__":
    evolve()
