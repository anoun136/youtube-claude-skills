---
name: yt-stats
description: >-
  A weekly (or any period) channel report from YouTube Analytics: views, watch hours, average %
  viewed, subscribers, by format (Shorts vs long), traffic sources and per video, compared with the
  previous period, plus impressions CTR from Studio when Chrome is connected, ending in what to
  repeat and what to stop. Use for "how is my channel doing", "weekly YouTube report", "my stats".
---

# Your week

API = `python3 ~/.claude/skills/yt-setup/ytapi.py`

1. **Numbers**: `API stats --days 7` (or 28). Writes a raw table to `~/.claude/youtube/stats/`.
   Analytics lags ~1-2 days; the period ends yesterday.
2. **CTR**: impressions and click-through rate aren't in the API. With Chrome: Studio, Analytics,
   Content (or Reach), last 7 days, note impressions and CTR overall and for each recent video.
   No Chrome → say they're missing; never estimate them.
3. **Read it like a producer** and write `~/.claude/youtube/stats/<date>.md`:
   - The 5 numbers that matter and their change: views, watch hours, avg % viewed, net subs, CTR.
   - Best and worst video of the period and the **one** clear difference (topic, title, thumbnail,
     length, hook grade from `/yt-retention`).
   - Where views came from (browse / suggested / search / Shorts feed) and what that implies
     (search growing → more search-first titles; suggested → package like the videos you're shown next to).
   - **Repeat**: one thing. **Stop**: one thing. **Try**: one experiment for next week.
   - Videos losing people early → suggest `/yt-retention` on them.
4. Compare with last week's file if it exists: did last week's "try" work?

Only report numbers that came from the API or Studio. Missing → say so.
