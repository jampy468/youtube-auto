#!/usr/bin/env python3
"""
AUTONOMOUS EVOLUTION LOOP (weekly self-improvement)

1. Reads persistent run history (knowledge/state.json).
2. Pulls YouTube stats for uploaded videos (views/likes/comments).
3. Scores themes by real engagement.
4. Mutates the title/hook library for format-2 themes:
   - generates honest paired title + thumbnail-hook variants (30-70 char titles,
     2-4 word hooks) that pass content_library validation,
   - keeps a capped per-theme library (newest 2 evolved entries),
   - optionally asks Gemini (if GEMINI_API_KEY is set) for extra angles.
5. Appends a human-readable entry to knowledge/evolution_log.md.

The loop only writes JSON/Markdown under knowledge/. It never edits code or
workflows, and it never stores misleading income/clickbait titles.

Run weekly via .github/workflows/evolve.yml; results are committed back to the repo.
"""
import json
import os
import random
import re
from datetime import datetime
from pathlib import Path

from content_library import DAILY_TOPICS, is_valid_hook, is_valid_pair

BASE_DIR = Path(__file__).parent
KNOWLEDGE_DIR = BASE_DIR / "knowledge"
STATE_FILE = KNOWLEDGE_DIR / "state.json"
EVOLVED_FILE = KNOWLEDGE_DIR / "evolved_topics.json"
LOG_FILE = KNOWLEDGE_DIR / "evolution_log.md"

MAX_VARIANTS_PER_THEME = 2
_DEFAULT_GEMINI_MODEL = "gemini-flash-latest"
_raw_model = os.environ.get("GEMINI_MODEL") or _DEFAULT_GEMINI_MODEL
GEMINI_MODEL = _raw_model if re.fullmatch(r"[A-Za-z0-9._-]+", _raw_model) else _DEFAULT_GEMINI_MODEL

# Honest long-form title formulas. Every candidate is validated with
# content_library.is_valid_pair() before it can be stored.
TITLE_FORMULAS = [
    ("howto", "How to {goal} (Honest Guide)"),
    ("listicle", "5 AI Tools for {topic}: What They Do and Where They Fail"),
    ("workflow", "AI for {topic}: Five Tools and a Practical Workflow"),
    ("mistakes", "{topic} With AI: Five Tools, Common Mistakes, and Next Steps"),
    ("honest", "An Honest Look at AI Tools for {topic}"),
]

# Theme-specific fill values + thumbnail hook pool (2-4 uppercase words).
THEME_ANGLES = {
    "ai_productivity": {
        "goal": "Save Time at Work With AI",
        "topic": "Productivity",
        "hooks": ["SAVE HOURS", "5 AI TOOLS", "WORK SMARTER", "FREE FIRST"],
    },
    "ai_money": {
        "goal": "Offer AI Services to Clients",
        "topic": "Client Services",
        "hooks": ["CLIENT SKILLS", "REAL STEPS", "HONEST GUIDE", "NO HYPE"],
    },
    "ai_research": {
        "goal": "Research Faster Without Getting Fooled",
        "topic": "Research",
        "hooks": ["VERIFY SOURCES", "5 AI TOOLS", "CITED ANSWERS", "FACTS FIRST"],
    },
    "ai_coding": {
        "goal": "Code Faster With AI Without Breaking Things",
        "topic": "Coding",
        "hooks": ["BUILD FASTER", "5 AI TOOLS", "TEST IT ALL", "CODE WITH AI"],
    },
    "ai_creative": {
        "goal": "Create Better Content With AI",
        "topic": "Creative Work",
        "hooks": ["REAL PROJECTS", "KNOW THE RULES", "CREATE SMARTER", "WHAT'S RISKY"],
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


def heuristic_variants(theme, rng, count=3, exclude=()):
    """Generate honest title/hook variants from formulas; skip invalid or used ones."""
    angles = THEME_ANGLES.get(theme["theme"])
    if not angles:
        return []
    taken = set(theme.get("titles", [])) | set(exclude)
    hooks = [h for h in angles["hooks"] if is_valid_hook(h)]
    if not hooks:
        return []
    out = []
    hook_order = rng.sample(hooks, len(hooks))
    for name, template in rng.sample(TITLE_FORMULAS, len(TITLE_FORMULAS)):
        if len(out) >= count:
            break
        title = " ".join(template.format(goal=angles["goal"], topic=angles["topic"]).split())
        hook = hook_order[len(out) % len(hook_order)]
        if title in taken or not is_valid_pair(title, hook):
            continue
        out.append({"title": title, "hook": hook, "formula": name})
        taken.add(title)
    return out


def gemini_variants(theme, top_titles, existing_titles=()):
    """Optional: ask Gemini (free tier) for fresh paired title/hook angles."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    try:
        import requests
        tools = ", ".join(t["name"] for t in theme.get("tools", []))
        prompt = (
            f"Write 3 honest YouTube long-form video titles for a video about "
            f"{theme.get('label', theme['theme'])} covering these five tools: {tools}. "
            "The video explains what each tool does, three practical steps, the honest "
            "limits, a workflow, common mistakes, and a recap. "
            f"Past titles: {top_titles or 'none yet'}. "
            f"Existing titles (do not repeat): {list(existing_titles) or 'none'}. "
            "Each title must be 30-70 characters, specific, and truthful: no income "
            "promises, no clickbait, no years, and no words like obsolete, replaced, "
            "cheating, secret, hack, or viral. Pair each title with a thumbnail hook "
            "of 2-4 uppercase words (max 16 characters) that complements the title. "
            'Return ONLY a JSON array like [{"title": "...", "hook": "..."}].'
        )
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{GEMINI_MODEL}:generateContent"
        )
        resp = requests.post(
            url,
            headers={"x-goog-api-key": api_key},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=30,
        )
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
        match = re.search(r"\[.*\]", text, re.DOTALL)
        items = json.loads(match.group(0) if match else text)
        out, seen = [], set(theme.get("titles", [])) | set(existing_titles)
        for item in items:
            title = " ".join(str(item.get("title", "")).split())
            hook = " ".join(str(item.get("hook", "")).split()).upper()
            if title in seen or not is_valid_pair(title, hook):
                continue
            out.append({"title": title, "hook": hook, "formula": "gemini"})
            seen.add(title)
        if not out:
            return None
        log(f"Gemini proposed {len(out)} valid variant(s) for {theme['theme']}")
        return out[:3]
    except Exception as e:
        log(f"Gemini unavailable (falling back to heuristics): {str(e)[:150]}")
        return None


def clean_evolved(raw_topics, base_by_theme):
    """Keep only valid format-2 evolved entries, dropping old schema entries."""
    cleaned = []
    for item in raw_topics:
        if not isinstance(item, dict):
            continue
        name = item.get("theme")
        base = base_by_theme.get(name)
        if item.get("format") != 2 or not base:
            continue
        titles = [" ".join(str(t).split()) for t in item.get("titles", []) if isinstance(t, str)]
        hooks = [" ".join(str(h).split()).upper() for h in item.get("hooks", []) if isinstance(h, str)]
        pairs = [(t, h) for t, h in zip(titles, hooks) if is_valid_pair(t, h)]
        if not pairs:
            continue
        cleaned.append({
            "theme": name,
            "format": 2,
            "titles": [p[0] for p in pairs],
            "hooks": [p[1] for p in pairs],
            "origin": "evolved",
            "created": str(item.get("created", "")),
            "formula": item.get("formula", []),
        })
    return cleaned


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

    topics = clean_evolved(existing.get("topics", []), base_by_theme)

    added = []
    for theme_name in ranked:
        base = base_by_theme[theme_name]
        existing_titles = sorted({
            title
            for topic in topics
            if topic["theme"] == theme_name
            for title in topic["titles"]
        })
        variants = gemini_variants(
            base, scores.get(theme_name, {}).get("top_titles", []), existing_titles
        )
        if not variants:
            variants = heuristic_variants(base, rng, exclude=existing_titles)
        titles, hooks, formulas = [], [], []
        for v in variants:
            if v["title"] in titles:
                continue
            if not is_valid_pair(v["title"], v["hook"]):
                continue
            titles.append(v["title"])
            hooks.append(v["hook"])
            formulas.append(v.get("formula", "heuristic"))
        if not titles:
            log(f"No valid variants for {theme_name}; keeping previous entries")
            continue
        new_topic = {
            "theme": theme_name,
            "format": 2,
            "titles": titles,
            "hooks": hooks,
            "origin": "evolved",
            "created": today,
            "formula": formulas,
        }
        same_theme = [t for t in topics if t["theme"] == theme_name and t.get("created") != today]
        same_theme.sort(key=lambda t: t.get("created", ""), reverse=True)
        topics = [t for t in topics if t["theme"] != theme_name]
        topics.extend(same_theme[: MAX_VARIANTS_PER_THEME - 1] + [new_topic])
        added.append((theme_name, new_topic["titles"]))

    topics.sort(key=lambda t: (t["theme"], t.get("created", "")))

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
    for theme_name, titles in added:
        lines.append(f"- **{theme_name}:** +{len(titles)} titles ({'; '.join(titles)})")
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
    for theme_name, titles in added:
        log(f"  + {theme_name}: {len(titles)} titles")


if __name__ == "__main__":
    evolve()
