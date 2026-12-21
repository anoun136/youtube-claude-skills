---
name: yt-retention
description: >-
  Finds the exact second people stop watching each video and why: pulls the real audience retention
  curve (100 points, plus how each moment compares with similar-length videos) and the captions via
  the API, matches drops and rewatch spikes to what was said, names the cause, and writes fixes into
  retention-notes.md that yt-script and yt-hook read. Use for "where do people stop watching",
  "why do people leave", "audience retention", "fix my next script".
---

# Where people stop watching

API = `python3 ~/.claude/skills/yt-setup/ytapi.py`, R = `python3 ~/.claude/skills/yt-retention/retention.py`
Only reads. Changes nothing on the channel.

## Which videos
`API videos --limit 30`. Default: the last 5 long videos plus the last 5 Shorts; or what the user names.
Say how many you're doing. Videos under ~2 days old or with few views have no curve yet.

## For each video
1. **Curve + transcript**
   ```bash
   API retention VIDEO_ID --out curve-VIDEO_ID.txt
   API captions VIDEO_ID --out VIDEO_ID.srt
   ```
   No API → Chrome: Studio, Content, video, Analytics, Engagement, audience retention. Hover along the
   graph and write `0:42 61%` lines (every 2-3 s near drops, every 15-30 s elsewhere); captions from
   Studio Subtitles or "Show transcript".
2. **Analyse**: `$R drops curve-VIDEO_ID.txt --srt VIDEO_ID.srt --top 5`
   It reports the 0:30 hook grade, steepest drops with what was said and a likely cause, rewatch spikes
   (best moments: hand them to `/yt-shorts`), weak stretches vs similar videos, and an end cliff.
3. **Judge the why yourself.** The script's cause is a guess from keywords. Read the words at each drop
   and pick the real cause: slow-intro, tangent, late-payoff, repeat, sponsor, ending-signal, confusing,
   dead-air, broken-promise, pacing. Shorts: a curve above 100% means loops (good); the swipe-away rate
   lives in Studio only.
4. **Write it down** (one line per real finding, with a concrete fix the next script can apply):
   ```bash
   $R note "Video title" 0:42 slow-intro "two-minute backstory before step 1" "open on step 1's result, backstory in one line at 1:30"
   ```

## Then
1. `$R patterns`: causes repeating across videos are the habits to fix first.
2. Show a table: video, second, said, cause, fix. Plus the hook grade per video and the top rewatch moments.
3. Offer: `/yt-script` for the next video (it reads these notes), `/yt-shorts` on the rewatch spikes.
