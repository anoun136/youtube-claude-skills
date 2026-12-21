---
name: yt-setup
description: >-
  One-time setup and health check for the yt-* YouTube skills: checks Python and ffmpeg, builds the
  channel profile, voice file and operating rules in ~/.claude/youtube/, and connects the official
  YouTube Data + Analytics API (owner signs in to Google themselves). Use for "set up my YouTube
  skills", "connect my channel", "yt doctor", or when another yt- skill finds setup missing.
---

# Set up the YouTube skills

Everything lives in `~/.claude/youtube/`. The engine is `~/.claude/skills/yt-setup/ytapi.py`
(called **API** below: `python3 ~/.claude/skills/yt-setup/ytapi.py <command>`).

## 1. Health check

```bash
python3 ~/.claude/skills/yt-setup/ytapi.py doctor
```

Read the result to the user in plain words. Missing ffmpeg only blocks `/yt-thumb` and
`/yt-shorts` (Mac: `brew install ffmpeg-full`; Windows: `winget install ffmpeg`). Ask before installing anything.

## 2. Profile, voice, rules

Copy any missing file from `~/.claude/skills/yt-setup/templates/` into `~/.claude/youtube/` and fill it
**with** the user, not for them:

- `channel.md`: ask the questions in the template. If the API is connected, prefill name, handle and
  top videos from `API whoami` and `API videos --limit 30`, and show what you filled.
- `voice.md`: needs real samples. With the API connected, download captions of their 3 most-viewed
  long videos (`API captions VIDEO_ID --out /tmp/...srt`); otherwise ask for 2-3 scripts or transcripts.
  Fill the template only from what is in the samples, quoting real lines. Never invent a voice.
- `rules.md`: walk through it and record their choices. Default stays strict: posting, uploading and
  editing live videos always need a yes in chat.

## 3. Connect the YouTube API (recommended)

Gives exact retention curves, comments, captions, stats and uploads without screen-scraping. The user
does each Google step themselves; never type their password, never create accounts for them.
Walk them through, one step at a time, waiting for "done":

1. console.cloud.google.com, new project (any name, e.g. "my-yt-assistant").
2. **APIs & Services, Library**: enable **YouTube Data API v3** and **YouTube Analytics API**.
3. **OAuth consent screen** (Google Auth Platform): External; app name; their email; add their own
   Google account under **Test users** (Audience). Tip: once it works, **Publish app** ("In production")
   or Google expires the login every 7 days. An unverified personal app is fine: they click
   "Advanced, continue" on the warning.
4. **Credentials, Create credentials, OAuth client ID, Desktop app**. Download the JSON.
5. Save it as `~/.claude/youtube/client_secret.json` (offer to move it from Downloads once they name the file).
6. Run `API auth`. A Google page opens; they pick the account that owns the channel (and the right
   brand account) and allow. Confirm with `API whoami`.

Quota: 10,000 units a day free. Reads cost 1 unit; a comment reply 50; an upload ~1,600 (about 6 a day).

## 4. Chrome fallback

Without the API, the skills read YouTube Studio through Claude in Chrome (Customize, Connectors,
Chrome, signed in to YouTube). Slower and less exact, but it also covers what the API lacks:
impressions/CTR and "When your viewers are on YouTube".

## 5. Done

Summarise what is ready and suggest a first run: `/yt-retention` on recent videos, then `/yt` for the next video.
Optional automation (offer, don't set up unasked): a weekly `/yt-stats` and a daily `/yt-reply` draft run
as scheduled tasks; posting still waits for the user's yes.
