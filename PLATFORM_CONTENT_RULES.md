# Platform Content Rules — YouTube · Instagram · Facebook

What this channel may publish, what it must never publish, and what each platform requires before content goes public.
Checked against official policies: **January 2027**. Policies change — re-check the source links at the bottom before relying on a rule.

> This is a practical guide for the `youtube-auto` pipeline (faceless AI-tool and productivity videos with synthetic voice and generated slides), not legal advice.

---

## 1. Quick comparison

| | YouTube | Instagram Reels | Facebook Reels |
|---|---|---|---|
| **Content standards** | YouTube Community Guidelines | Meta Community Standards | Meta Community Standards |
| **Format** | 16:9 MP4 (current pipeline: 1920×1080), thumbnail 1280×720 | MP4/MOV, H.264/HEVC + AAC, 23–60 fps, **3 s – 15 min**, ≤300 MB, **9:16 recommended** (0.01:1–10:1 accepted → 16:9 plays cropped/letterboxed) | Vertical 9:16 recommended; same Meta video rules |
| **AI disclosure** | Required **only** for realistic synthetic/altered content. Scripts, outlines, titles, thumbnails, captions and own-voice TTS are explicitly exempt | Meta adds **"AI info"** labels to photorealistic AI content when detected (metadata/watermarks) or disclosed; don't impersonate real people | Same as Instagram |
| **Monetization / reach** | YouTube Partner Program — original & authentic content; **"inauthentic content"** policy (renamed from "repetitious content", 15 Jul 2025) excludes mass-produced/repetitive uploads | Original, non-recycled content recommended; watermarked/reposted content deprioritized | Partner Monetization Policies — original content only; unoriginal/recycled content ineligible |
| **Default in this repo** | **Private** until reviewed in YouTube Studio | **Public immediately** when Drive hosting succeeds | **Public immediately** when Drive hosting succeeds |
| **Audience** | Mark **not made for kids**; no children as subjects | Same | Same |

---

## 2. What you CAN publish (green zone for this channel)

Allowed on all three platforms when it is original, accurate, and non-deceptive:

- AI tool tutorials, lists, comparisons, and productivity workflows (e.g. "7 Free AI Tools That Replace Paid Software")
- Original narration/scripts, generated slides, programmatic graphics, gTTS voiceover, custom thumbnails
- Educational career, business, and money tips **with honest caveats** — not income guarantees
- Tool and brand names mentioned descriptively (nominative reference); linking to official tool sites is fine
- Commentary, opinions, and explainers that add real information

**Format fit for this pipeline**

- YouTube: current 1920×1080 16:9 MP4 is ideal.
- Instagram Reels: API accepts 0.01:1–10:1, but **9:16 (1080×1920) is recommended** to avoid cropping or blank bars. The pipeline's 16:9 video will be accepted but shown with heavy letterboxing — render a 9:16 cut before enabling Reels for good results.
- Facebook Reels: same — vertical 9:16 performs best.

---

## 3. What you must NOT show or say (prohibited everywhere)

These violate YouTube Community Guidelines and/or Meta Community Standards and risk strikes, removal, or account bans:

| Category | Examples |
|---|---|
| **Hate & harassment** | Slurs, attacks on protected groups, bullying, targeted harassment, threats |
| **Violence & dangerous acts** | Graphic violence, violent threats, dangerous challenges/stunts, terrorist/extremist content |
| **Sexual & child safety** | Nudity, porn, sexual exploitation, any sexualization of minors, child endangerment |
| **Self-harm** | Promotion or instruction of suicide, self-injury, or eating disorders |
| **Illegal / regulated goods** | Sale or facilitation of drugs, weapons, stolen data, counterfeit goods |
| **Spam, scams & deception** | Get-rich-quick scams, phishing, malware links, fake giveaways, impersonation, fake engagement (bought views/likes/comments/followers) |
| **Harmful misinformation** | Medical misinformation (fake cures/treatments), election interference, manipulated media with intent to deceive |
| **Privacy** | Doxxing, exposing emails/phone numbers/addresses, filming people without consent, personal data of minors |
| **Intellectual property** | Copyrighted music, movie/TV clips, stock footage, paid courses/books, cracked/pirated software, someone else's thumbnails |
| **Platform abuse** | Keyword stuffing, misleading metadata, clickbait thumbnails that misrepresent content, external links to spam/malware |

**Platform-specific watch-outs**

- **YouTube Thumbnails policy** — no nudity/sexual imagery, violence, shocking content, or misleading visuals.
- **YouTube External links policy** — links in descriptions must not lead to spam, scams, or malware.
- **Meta "Inauthentic Behavior" & "Prohibited Commercial Practices"** — no fake accounts, bot-driven engagement, or deceptive business practices.
- **Meta "Spam" & "Third-Party Intellectual Property Infringement"** — no repetitive reposting or unlicensed assets.

---

## 4. AI disclosure rules

### YouTube

YouTube requires creators to disclose realistic (photorealistic) AI-generated or meaningfully AI-altered content in Studio → **AI use** when content:

- makes a real person appear to say or do something they didn't,
- alters footage of a real event or place,
- generates a realistic scene that didn't occur,
- creates music that is the main focus of the video.

**Not required** for non-realistic AI content or minor/aesthetic edits. YouTube's own examples of exempt uses include: **scripts, outlines, titles, thumbnails, captions, infographics, idea generation, and cloning your own voice for voiceover**.

**For this pipeline:** generated slides + gTTS voice + AI-assisted script = **no YouTube AI disclosure required**. Add a clear line in the description anyway (good practice and viewer trust):

> Script, visuals, and voiceover are generated with AI tools for educational purposes.

### Instagram & Facebook (Meta)

- Meta labels content **"AI info"** when it detects AI signals (metadata like C2PA/IPTC, invisible watermarks) or when the creator discloses it. Labels apply mainly to photorealistic content.
- Do not create realistic deepfakes of real people; do not use synthetic voices of real people without consent.
- For this pipeline, a caption/description note such as "AI-generated voiceover and visuals" is acceptable and transparent.

---

## 5. Monetization & reach rules (avoid the auto-channel traps)

### YouTube Partner Program

- **Original & authentic content:** the July 15, 2025 **"inauthentic content"** update clarified that **repetitive or mass-produced** content is not monetizable. Reused-content reviews still apply to clips/compilations/reactions without meaningful commentary.
- **Risk for automated uploads:** templated slides with thin narration can be judged inauthentic. Mitigate by:
  - varying topics/formats and adding genuinely useful, accurate information and original commentary,
  - reviewing each video in YouTube Studio before its scheduled `publishAt` time (uploads are scheduled, not left private),
  - avoiding daily near-identical uploads on the same theme.
- **Advertiser-friendly guidelines** — profanity, violence, adult themes, and controversial topics can get limited ads even when the video stays up.
- **YPP entry** also needs subscriber + watch-hour milestones and a clean channel (no active strikes).

### Instagram / Facebook

- **Original content only** for monetization and best reach; unoriginal/recycled/reposted content (especially with other platforms' watermarks) is deprioritized or ineligible for bonuses/ads.
- **Authentic engagement** — no bought/automated likes, comments, or followers.
- Branded content needs the paid-partnership label; affiliate links need clear disclosure (FTC/ASA-style).

---

## 6. Rules specific to this pipeline

**Titles and claims**

- "Stop Paying For X — AI Does It Free" is fine **only if** the video really shows free tools; verify current pricing claims before publishing.
- Avoid guaranteed outcomes: "$5,000/month guaranteed", "replaces your job", "never pay again" → use "can", "may", "in this video".
- Avoid misleading clickbait: title/thumbnail must match the video content.
- Do not use "hacked", "cheating" framing if it implies illegal or deceptive access — legal free tools only.

**Assets**

- Current pipeline: generated gradients, system fonts, gTTS audio → safe.
- Never add copyrighted music, stock footage, logos, or screenshots without a licence.
- Do not put private or third-party personal data in videos, filenames, metadata, or commits.

**Audience settings**

- Mark all content **not made for kids**; do not add child-directed characters, toys, or songs.
- Keep the channel's audience setting at "not made for kids".

**Before a scheduled YouTube video goes public (review in YouTube Studio before `publishAt`)**

- [ ] Tool names, features, and pricing claims are accurate as of today
- [ ] Title and thumbnail match the actual video content (no false promises)
- [ ] No income guarantees, medical claims, or superlatives you cannot support
- [ ] No copyrighted music/clips/photos/logos beyond fair-use commentary
- [ ] No personal data of the creator or others (emails, faces, addresses, usernames)
- [ ] Description includes the AI-assistance note and any affiliate/sponsor disclosure
- [ ] "Made for kids" is off; language is clean (advertiser-friendly)
- [ ] For Reels: confirm vertical-friendly framing or render 9:16 before enabling Drive uploads

---

## 7. If something goes wrong

- **YouTube:** set the video private/unlisted immediately; review or remove violating content; use Studio appeals only when content genuinely complies.
- **Meta:** delete the reel/post from the IG account or FB Page; check Account Status in Meta Business Suite for restrictions.
- For repeated auto-upload issues, **disable the automatic step** (leave `GOOGLE_DRIVE_*` or social secrets unset on YouTube-private mode) until fixed — the pipeline skips that step automatically.

---

## 8. Official sources

- YouTube Community Guidelines — <https://support.google.com/youtube/answer/9288567>
- YouTube Spam & deceptive practices — <https://support.google.com/youtube/answer/2801973>
- YouTube Thumbnails policy — <https://support.google.com/youtube/answer/9229980>
- YouTube Misinformation policies — <https://support.google.com/youtube/answer/10834785>
- YouTube Medical misinformation — <https://support.google.com/youtube/answer/13813322>
- YouTube Disclosing use of GenAI content — <https://support.google.com/youtube/answer/14328491>
- YouTube channel monetization policies (incl. inauthentic content update) — <https://support.google.com/youtube/answer/1311392>
- YouTube Advertiser-friendly content guidelines — <https://support.google.com/youtube/answer/6162278>
- YouTube copyright — <https://www.youtube.com/copyright>
- Meta Community Standards — <https://transparency.meta.com/policies/community-standards/>
- Meta AI-generated content labeling — <https://about.fb.com/news/2024/04/metas-approach-to-labeling-ai-generated-content-and-manipulated-media/>
- Facebook Partner Monetization Policies — <https://www.facebook.com/business/help/1698455969199872>
- Instagram Platform Reel specifications — <https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media>
