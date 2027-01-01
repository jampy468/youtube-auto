<div align="center">

# 🤖 youtube-auto

### Fully automated daily AI videos — made, published, and self-improved while you sleep.

Generate a faceless video, thumbnail, and metadata every day — publish to **YouTube**, **Instagram Reels**, and **Facebook Reels** — then **evolve the content strategy weekly** from real performance data. All on GitHub Actions for **$0/month**.

[![Daily Automation](https://github.com/jampy468/youtube-auto/actions/workflows/daily-automation.yml/badge.svg?branch=main)](https://github.com/jampy468/youtube-auto/actions/workflows/daily-automation.yml)
[![Weekly Self-Evolution](https://github.com/jampy468/youtube-auto/actions/workflows/evolve.yml/badge.svg?branch=main)](https://github.com/jampy468/youtube-auto/actions/workflows/evolve.yml)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Cost](https://img.shields.io/badge/cost-%240%2Fmonth-brightgreen)](https://github.com/jampy468/youtube-auto/actions)

[How it works](#how-it-works) · [Self-evolution](#weekly-self-evolution) · [Setup](#setup) · [Configuration](#configuration) · [Public vs. private](#public-vs-private-what-gets-shared-and-what-never-does) · [Platform rules](#platform-content-rules) · [Status](#current-status--known-limitations)

</div>

---

## What you get

- **One new long-form video every day** — 6–8 minute (≈6–7 min neural voice; ≈8 min when gTTS fallback runs), 1280×720 MP4 built from 24 designed, animated slides with a neural voiceover, mastered audio, burned captions, and a chapter progress bar
- **Honest packaging** — 3-element thumbnails and 50–70 character titles validated against clickbait/income-claim patterns, plus chaptered descriptions and an uploaded English SRT
- **Zero-cost stack** — GitHub Actions, FFmpeg, Pillow, edge-tts (gTTS fallback), YouTube Data API, Meta Graph API
- **Automatic publishing** — YouTube every run; Instagram Reels and Facebook Reels once Drive hosting is enabled
- **Repo as memory** — every run and every strategy change is committed back to `knowledge/`
- **Weekly self-improvement** — the pipeline scores its own themes from YouTube stats and writes validated title/hook pairs for next week
- **No servers, no laptop** — runs entirely on GitHub's free runners on a fixed schedule

### Cost breakdown

| Component | Tool | Cost |
|---|---|---|
| Scheduler / compute | GitHub Actions | Free (public repo) |
| Video assembly | FFmpeg + Pillow | Free |
| Voiceover | edge-tts neural voice, gTTS fallback | Free |
| Audio mastering + burned captions | FFmpeg (loudnorm, libass) | Free |
| Thumbnail | Pillow | Free |
| YouTube upload + captions | YouTube Data API v3 | Free (OAuth quota) |
| Video hosting for Reels | Google Drive API | Free (15 GB) |
| Instagram + Facebook Reels | Meta Graph API | Free |
| Weekly title/hook generation | Deterministic formulas, optional Gemini free tier | Free |
| **Total** | | **$0 / month** |

---

## How it works

```
GitHub Actions — Daily (02:00 UTC)                    GitHub Actions — Weekly (Sun 04:00 UTC)
┌─────────────────────────────────────────┐           ┌─────────────────────────────────────────┐
│ daily_automation.py                     │           │ evolve.py                               │
│  1. Pick topic  (5 themes, title+hook)  │           │  1. Read knowledge/state.json           │
│  2. Script      24 scenes / 9 chapters  │           │  2. Fetch YouTube stats for uploads     │
│  3. Video       neural TTS + 24 slides  │           │  3. Score themes by engagement          │
│  4. Captions    burned ASS + SRT file   │           │  4. Generate validated title/hook pairs │
│  5. Thumbnail   3-element 1280×720 PNG  │           │  5. Update topic library (capped)       │
│  6. Metadata    chapters / tags / desc  │           │  6. Append knowledge/evolution_log.md   │
│  7. Upload      YouTube + captions      │           │  7. Commit knowledge/ back to repo      │
│  8. Host + Reels  Drive → Meta Graph    │           └───────────────────┬─────────────────────┘
│  9. Commit      knowledge/state.json    │                               │
└───────────────────┬─────────────────────┘                               │
                    └──────────────► knowledge/ (repo = persistent memory) ◄┘
```

### Daily pipeline (`daily_automation.py`)

| Step | What happens | Implementation |
|---|---|---|
| 1. Topic | Rotates through 5 themes (productivity, services, research, coding, creative) and paired titles/hooks from the base library + evolved entries; avoids repeating recent titles | `content_library.py` + `knowledge/evolved_topics.json` |
| 2. Script | Builds 24 scenes: 3-part cold open, 5 tools × (intro, 3 steps, honest limit), workflow, common mistakes, recap + CTA; 9 chapter spans from real audio timings | `script_engine.py` |
| 3. Video | edge-tts neural voice (`en-US-AndrewNeural`) with retries and gTTS fallback; per-scene audio joined with natural pauses and mastered (`loudnorm -15 LUFS`, 48 kHz stereo); 1920×1080 designed slides rendered with Pillow and cut into alternating zoompan clips → 1280×720 30 fps H.264/AAC MP4 | `media_engine.py` |
| 4. Captions | Word-timed captions burned into the video (ASS) plus an English `.srt` uploaded to YouTube; sliding progress bar along the bottom | `media_engine.py` + `youtube_uploader.py` |
| 5. Thumbnail | 1280×720 PNG with three elements only: topic label, 2–4 word hook (upper area, readable at 168×94), accent bar | `create_thumbnail()` |
| 6. Metadata | Keyword-led first line, tool list, chapter timestamps, tags (5–10), hashtags (3–5), CTA; category 28 (Science & Technology), scheduled publish time (`publishAt`, next free 15:00 UTC slot) | `generate_metadata()` |
| 7. YouTube | Direct upload via YouTube Data API v3 (OAuth 2.0) as scheduled (`private` + `publishAt`; YouTube makes it public automatically at that time), SRT captions track, custom thumbnail when the channel is phone-verified | `youtube_uploader.py` |
| 8. Hosting + Reels | Uploads MP4 to Google Drive, makes it link-readable, posts Instagram Reels and Facebook Page Reels | `drive_uploader.py` + `social_uploader.py` |
| 9. State | Saves `theme`, `title`, `hook`, `origin`, duration, caption count, upload flags to `knowledge/state.json` and commits it | workflow step |

### Weekly self-evolution (`evolve.py`)

- **Memory:** the repository is the memory between ephemeral runners (`knowledge/` is committed back with `[skip ci]`).
- **Scoring:** pulls YouTube `views`, `likes`, `comments` for every recorded `youtube_id`; theme score = average `views + 5×likes + 20×comments`.
- **Mutation:** for each theme, generates 3 fresh title + hook pairs from five long-form formulas (how-to, listicle, workflow, mistakes, honest look). Hooks come from a per-theme 2–4 word pool.
- **Validation:** every candidate must pass `content_library.is_valid_title()` (30–70 chars) and `is_valid_hook()` (2–4 uppercase words, ≤16 chars), and must not match banned patterns (income promises, `$` amounts, "replace/obsolete", "cheating", "secret hack", "viral", 4-digit years, clickbait adjectives, jobs-destroyed claims). Invalid pairs are dropped.
- **Optional AI:** if the `GEMINI_API_KEY` secret is set, Gemini proposes 3 pairs per theme under the same honesty prompt; output goes through the same validators. Any failure falls back silently to the deterministic formulas.
- **Selection:** keeps at most 2 evolved entries per theme (newest first) in `knowledge/evolved_topics.json`; legacy entries without `format: 2` are discarded.
- **Changelog:** every run appends a dated entry to `knowledge/evolution_log.md`.
- **Guardrail:** the loop only writes JSON/Markdown under `knowledge/` — it never edits source code or workflows.

---

## Repository layout

```
youtube-auto/
├── .github/workflows/
│   ├── daily-automation.yml    # Daily: generate + publish + persist state
│   └── evolve.yml              # Weekly: stats-driven topic evolution
├── knowledge/                  # Persistent memory (committed by workflows)
│   ├── state.json              # Run history + used titles + upload IDs
│   ├── evolved_topics.json     # Evolved topic library + theme scores
│   └── evolution_log.md        # Human-readable evolution changelog
├── daily_automation.py         # Main daily pipeline: topic → video → metadata → uploads → state
├── content_library.py          # 5 format-2 themes (titles, hooks, tools, workflow, mistakes) + validators
├── script_engine.py            # 24-scene long-form script builder, chapters, timestamps
├── media_engine.py             # Neural TTS, audio mastering, slides, captions, video, thumbnail
├── evolve.py                   # Weekly self-evolution logic (honest title/hook pairs)
├── youtube_uploader.py         # YouTube Data API v3 uploader (+ SRT captions track)
├── channel_branding.py         # One-time channel setup: banner, About, keywords, watermark via API
├── branding/                   # Generated channel assets (banner_2560x1440, avatar_800, watermark_150)
├── drive_uploader.py           # Google Drive hosting (public link for Reels)
├── social_uploader.py          # Meta Graph API: Instagram Reels + Facebook Reels
├── tests/test_pipeline.py      # Fast unit tests (no network / ffmpeg)
├── check_status.py             # Local status dashboard
├── requirements.txt            # Python dependencies
├── .env.template               # Local env template
└── legacy scripts (repo root)  # Not used by CI; kept for local/manual workflows
    ├── build.py, batch_build.py, build_videos_04_05.py, make_thumbnail.py, pro_thumbnails.py
    ├── upload_all_platforms.py, setup_credentials.py
    ├── run_now.bat, setup_scheduler.bat, Dockerfile, docker-compose.yml, entrypoint.sh, deploy_oracle.sh
    └── DEPLOYMENT_GUIDE.md
```

---

## Workflows

| Workflow | File | Schedule | Manual trigger | Purpose |
|---|---|---|---|---|
| Daily AI Automation | `daily-automation.yml` | `0 2 * * *` (02:00 UTC daily) | `gh workflow run daily-automation.yml` (`-f force=true` to run again the same day) | Generate + upload video, persist state |
| Weekly Self-Evolution | `evolve.yml` | `0 4 * * 0` (Sundays 04:00 UTC) | `gh workflow run evolve.yml` | Score stats, evolve topics, commit changelog |

Both workflows request `contents: write` so they can commit `knowledge/` back to the repo. Daily content videos/thumbnails/logs are uploaded as the `daily-content-<run>` artifact (30-day retention).

---

## Setup

### 1. Repository secrets

| Secret | Required | Purpose |
|---|---|---|
| `YOUTUBE_CREDENTIALS` | Yes | Full JSON of the Google OAuth desktop client (`youtube_credentials.json`) |
| `YOUTUBE_TOKEN` | Yes | Base64 of `youtube_token.pickle` (YouTube upload + stats scopes) |
| `GOOGLE_DRIVE_CREDENTIALS` | For Reels | Full JSON of Drive OAuth client (same Google account works) |
| `GOOGLE_DRIVE_TOKEN` | For Reels | Base64 of `google_drive_token.pickle` |
| `INSTAGRAM_IG_USER_ID` | For Reels | Instagram Business account ID |
| `FACEBOOK_PAGE_ID` | For Reels | Facebook Page ID |
| `FB_PAGE_ACCESS_TOKEN` | For Reels | Long-lived Facebook Page access token |
| `GEMINI_API_KEY` | Optional | Free-tier Gemini key for AI-proposed title angles in weekly evolution |
| `GEMINI_MODEL` (repo variable) | Optional | Override model (default `gemini-flash-latest`) |
| `YTAUTO_PUBLISH_UTC` (repo variable) | Optional | Daily YouTube publish slot in UTC `HH:MM` (default `15:00`) |

### 2. Google Cloud (YouTube + Drive)

1. Enable **YouTube Data API v3** and **Google Drive API** in the Cloud project.
2. Create an OAuth 2.0 Client (Desktop app) and save the JSON as `youtube_credentials.json` (copy it to `google_drive_credentials.json`).
3. Authenticate once locally and encode tokens:

```bash
pip install -r requirements.txt
python youtube_uploader.py    # browser consent → youtube_token.pickle
python drive_uploader.py      # browser consent → google_drive_token.pickle
base64 -w 0 youtube_token.pickle      # → YOUTUBE_TOKEN secret
base64 -w 0 google_drive_token.pickle # → GOOGLE_DRIVE_TOKEN secret
```

On Windows PowerShell: `[Convert]::ToBase64String([IO.File]::ReadAllBytes("youtube_token.pickle"))`.

### 3. Meta (Instagram + Facebook)

1. Create a Meta app, Business portfolio, Facebook Page, and link an Instagram Business account.
2. Generate a long-lived Page access token with `pages_manage_posts`, `instagram_basic`, `instagram_content_publish`, `pages_read_engagement`.
3. Store `INSTAGRAM_IG_USER_ID`, `FACEBOOK_PAGE_ID`, `FB_PAGE_ACCESS_TOKEN` as secrets.

### 4. Run locally

```bash
pip install -r requirements.txt        # needs ffmpeg on PATH and network access for edge-tts
cp .env.template .env                  # add local IDs / tokens if needed
python daily_automation.py             # full daily run (set YTAUTO_DRY_RUN=1 to skip uploads)
python evolve.py                       # one evolution step
python check_status.py                 # local status dashboard
python -m pytest tests/ -q             # fast unit tests
```

> Local runs write generated media into git-ignored `daily_content/`; state and evolution files live in `knowledge/` and are tracked. Dry-run overrides: `YTAUTO_DRY_RUN=1`, `YTAUTO_FORCE=1` (ignore the once-per-day guard), `YTAUTO_PUBLISH_UTC=HH:MM` (YouTube publish slot, default `15:00` UTC), plus optional `YTAUTO_CONTENT_DIR`, `YTAUTO_ASSETS_DIR`, `YTAUTO_KNOWLEDGE_DIR`.

---

## Configuration

- **Add a theme:** add a format-2 entry to `DAILY_TOPICS` in `content_library.py` (keys: `theme`, `format: 2`, `label`, `titles`/`hooks` ×4, `openers` ×3, `tools` ×5, `workflow` ×2, `mistakes` ×2, `recap` ×2), a matching palette in `PALETTES` in `media_engine.py`, angles in `THEME_ANGLES` in `evolve.py`, and copy in `THEME_SEO` in `daily_automation.py`.
- **Content honesty rules:** `is_valid_title()` / `is_valid_hook()` in `content_library.py` enforce length, format, and banned patterns at load time and on every evolved candidate.
- **Tune evolution:** engagement weights in `score_themes()`, library size via `MAX_VARIANTS_PER_THEME`, formulas in `TITLE_FORMULAS`, prompts in `gemini_variants()`.
- **Tune media:** voice/rate, mastering filter, slide layout, caption style, and progress bar live in `media_engine.py` (`VOICE`, `AUDIO_FILTER`, `make_slide()`, `write_captions()`).
- **Channel branding:** `python channel_branding.py --generate-only` rebuilds `branding/` (banner, avatar, watermark); `python channel_branding.py` applies banner, About description, keywords, and watermark to the connected channel via YouTube Data API. The channel **name** and **profile picture** have no Data API support — change them manually in YouTube Studio → Customization using `branding/avatar_800.png` (name: `AI Without Hype`, tagline: `Real tools. Real limits. New video daily.`).
- **Change schedule:** edit the `cron` entries in `.github/workflows/*.yml`.
- **Publish schedule:** uploads are scheduled by default (`privacyStatus: "private"` + `publishAt`, which YouTube requires for scheduled publishing). Default slot is 15:00 UTC each day, skipping dates already taken by earlier videos; override with the `YTAUTO_PUBLISH_UTC` env var or repo variable (e.g. `18:00`).

---

## Agent skills

The project is maintained by OpenCode using locally installed agent skills. Every third-party skill was audited with SkillSpector (`--no-llm --format json`) before installation; only SAFE verdicts were installed.

| Skill | Source | SkillSpector | Status |
|---|---|---|---|
| `youtube-automation` | claude-office-skills | 0 · LOW · SAFE | Installed |
| `viral-hook-generator` | automation-creators | 0 · LOW · SAFE | Installed |
| `self-evolving-automation` | Clean-room (this repo) | 0 · LOW · SAFE | Installed — documents the loop above |
| `social-publisher`, `content-engine`, `short-video-distribution`, `video-editing`, `automation-audit-ops`, `youtube`, `instagram`, `facebook-strategy` | — | Previously installed | Available |
| `youtube-title-optimizer` | automation-creators | 21 · MEDIUM · CAUTION | Skipped — replaced by clean-room `self-evolving-automation` |
| `ai-content-pipeline-builder` | spirit-sh/superpowers | 12 · LOW (6 MEDIUM) | Skipped — unpinned installer refs + paid inference.sh |
| `youtube-script-generator` | automation-creators | 14 · LOW (3 MEDIUM) | Skipped — low value |

---

## Current status & known limitations

- **Daily + weekly workflows pass end-to-end**; YouTube uploads and state persistence work.
- **Longer render per run:** each video runs about 6–7 minutes with the neural voice (about 8 minutes when the gTTS fallback takes over), built from 24 scenes, 24 synthesized segments, 24 rendered slides and a final mux. It takes several minutes on a runner, still well inside the 300-minute job timeout.
- **Voice fallback:** neural TTS uses `edge-tts` (free, no API key); if that endpoint is blocked or fails after retries, the run automatically falls back to gTTS so uploads are never blocked. Check the run log for the chosen engine.
- **Captions:** burned captions are always in the video; the separate English `.srt` track upload is best-effort and logged — a caption failure does not fail the video upload.
- **YouTube custom thumbnails** return 403 until the channel is phone-verified: <https://www.youtube.com/verify>. The uploaded video and metadata still go through.
- **Scheduled publishing:** YouTube requires scheduled videos to be uploaded `private` with `publishAt`; the API publishes them publicly automatically at that timestamp. The uploader uses the next free daily 15:00 UTC slot from `knowledge/state.json`.
- **Instagram/Facebook Reels** are skipped until **Google Drive API** is enabled in the Google Cloud project.
- **OAuth tokens in "Testing" apps expire after 7 days** — if uploads fail with `invalid_grant`, re-authenticate locally and update the `*_TOKEN` secrets.
- **Drive hosting is link-public** (`anyone: reader`) because Meta needs a public video URL; clean up old files periodically if desired.
- **YouTube uploads are scheduled, not left private:** each video is uploaded with `privacyStatus: "private"` + `publishAt` at the next free daily slot (default 15:00 UTC), and YouTube makes it public automatically at that time. Review in YouTube Studio before the slot if you want to make changes.
- **No view or income guarantees:** the pipeline improves packaging and consistency from real stats, but YouTube/Instagram/Facebook reach depends on many factors outside this repo. Titles, hooks, and thumbnails are validated to stay truthful rather than chase clicks.
- **Reels format:** videos are rendered 16:9 (1280×720) for long-form YouTube; Meta accepts 16:9 but crops/letterboxes it. Render a 9:16 variant before treating Reels as a primary channel.
- **Legacy scripts** (batch builders, Docker/Oracle deployment, Windows Task Scheduler helpers) are kept for reference but are not part of the CI flow.

## Public vs. private: what gets shared and what never does

### Public today

| Item | Where | Visibility |
|---|---|---|
| Source code, workflows, README, legacy scripts | GitHub repo (public) | Anyone on the internet |
| `knowledge/state.json`, `evolved_topics.json`, `evolution_log.md` | GitHub repo | Anyone — includes title/hook strategy, theme scores, video IDs, upload flags |
| Workflow artifacts (`daily_content/`, `output/`, `batch_output/`) | Actions run artifacts, 30-day retention | Accessible to anyone who can read the repo — treat as public |
| Workflow logs and job summaries | Actions run page | Anyone |
| Uploaded YouTube videos | YouTube channel | **Scheduled** — uploaded `private` with `publishAt` at the next free 15:00 UTC slot; YouTube publishes them automatically at that time |
| Instagram Reels + Facebook Reels | Linked IG account / FB Page | **Public immediately** once Drive hosting succeeds — `social_uploader.py` publishes live, with no draft stage |
| Hosted MP4 for Reels | Google Drive | **Anyone with the link** (`anyone: reader`) — required so Meta can fetch it; delete old files periodically |
| Channel / Page identity | YouTube, Instagram, Facebook | Public on every post (account names, captions, hashtags) |

> **Want the strategy private?** Make the GitHub repo private. Code and workflows hide, but free Actions minutes drop from unlimited to 2,000/month (still plenty for this pipeline), and workflow status badges stop rendering publicly. Unpublish artifacts or shorten retention if you also don't want generated videos downloadable.

### Never public — secrets and local-only files

| Secret / file | Lives in | What exposure means |
|---|---|---|
| `youtube_credentials.json`, `google_drive_credentials.json` | Local disk only (gitignored) | Contains OAuth **client secret** — rotate in Google Cloud Console if leaked |
| `youtube_token.pickle`, `google_drive_token.pickle` | Local disk; base64 copies in `YOUTUBE_TOKEN` / `GOOGLE_DRIVE_TOKEN` secrets | Refresh tokens grant full upload/Drive access — re-authenticate and update secrets if leaked |
| `FB_PAGE_ACCESS_TOKEN` | GitHub secret only | Can post/manage the Facebook Page — regenerate in Meta Business settings |
| `INSTAGRAM_IG_USER_ID`, `FACEBOOK_PAGE_ID` | GitHub secrets only | Not passwords, but account-specific config — keep out of the repo anyway |
| `GEMINI_API_KEY` | GitHub secret only | Billable/quota access to Gemini — revoke in Google AI Studio |
| `.env` | Local disk only (gitignored) | Local overrides — never commit |
| `.env.template`, `youtube_credentials.template.json` | Repo | Placeholders only — safe to publish |

Rules that keep this true:

- `.gitignore` blocks `*credentials.json`, `*token.pickle`, `.env`, and all generated media (`daily_content/`, `*.mp4`, `*.mp3`, `*.png`, …).
- Tokens and keys live only in GitHub Actions secrets; GitHub masks them in logs. Never `echo` them in workflows, and never paste them into issues, PRs, commits, screenshots, or chat.
- If a secret ever touches chat, shell history, screenshots, or a commit, treat it as compromised and rotate it — rewriting git history does not revoke a leaked credential.
- Quick local check before pushing:

```bash
git ls-files | grep -iE "credential|token|pickle|\.env$"   # only template files should appear
```

### Posting safety defaults

- **YouTube is scheduled by default:** uploads go out automatically at the scheduled `publishAt` time (default 15:00 UTC, one per day). Review or edit in YouTube Studio before that time if needed; to hold a video back, clear its schedule there.
- **Reels are live immediately:** there is no review step for Instagram/Facebook. To test without publishing publicly, leave `GOOGLE_DRIVE_*` unset (Drive failures skip the Reels step) or remove the `INSTAGRAM_IG_USER_ID` / `FACEBOOK_PAGE_ID` secrets.
- **Content & disclosure rules:** see [Platform content rules](#platform-content-rules) below.

## Platform content rules

What this channel publishes (AI tools, tutorials, productivity tips with synthetic voice + generated slides) is allowed on all three platforms — **if** it stays accurate, original, and within each platform's Community Guidelines. Full guide with sources: [`PLATFORM_CONTENT_RULES.md`](PLATFORM_CONTENT_RULES.md).

| | YouTube | Instagram Reels | Facebook Reels |
|---|---|---|---|
| **Format** | 16:9 1280×720 MP4 (6–8 min; ≈8 min when gTTS fallback runs); 1280×720 thumbnail; burned + uploaded captions | MP4 H.264/AAC, 3 s–15 min, ≤300 MB, **9:16 recommended** (16:9 accepted but cropped/letterboxed) | Vertical 9:16 recommended; same Meta rules |
| **AI disclosure** | Required only for realistic synthetic/altered content — scripts, thumbnails, captions, own-voice TTS are exempt | Meta "AI info" label for photorealistic AI content; never impersonate real people | Same as Instagram |
| **Monetization / reach** | Original & authentic content only — July 2025 "inauthentic content" policy excludes mass-produced/repetitive uploads | Original, non-watermarked content recommended; recycled content deprioritized | Partner Monetization Policies — original content only |
| **Default in this repo** | **Scheduled** (`publishAt`, public automatically at the slot) | **Public immediately** once Drive hosting works | **Public immediately** once Drive hosting works |

- ✅ **Allowed:** AI tool tutorials and comparisons, productivity workflows, original narration, generated slides + synthetic neural voice, free-vs-paid breakdowns, educational tips with honest caveats.
- 🚫 **Never:** hate/harassment, nudity/sexual content, violence or dangerous acts, self-harm, illegal goods, scams/spam/fake engagement, harmful medical/election misinformation, doxxing or others' private data, copyrighted music/clips, impersonation.
- ⚠️ **Auto-channel traps:** no guaranteed income or "replaces your job" claims; titles/thumbnails must match the video; verify pricing claims before publishing; avoid repetitive template spam (YouTube "inauthentic content"); mark content **not made for kids**; disclose sponsors/affiliates; render 9:16 before enabling Reels.
- **Before switching a YouTube video to public:** verify tool names/pricing, check claims + thumbnails, add the AI-assistance note to the description, confirm no copyrighted assets or personal data, confirm "made for kids" is off.

## Roadmap ideas

- Optional AI key (`GEMINI_API_KEY`) for richer weekly angle generation.
- Scale engagement scoring to per-title/palette choices (A/B testing).
- Multi-channel forks (one repo per channel, same pipeline).
