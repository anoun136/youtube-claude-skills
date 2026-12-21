---
name: yt-plan
description: >-
  Plans the upload week: which long video and Shorts go out on which day and hour, timed to when the
  channel's viewers are on YouTube (Studio's audience-activity card via Chrome, weekday data via the
  API), sized to what the user can really produce, with every prep step dated. Use for "plan my week",
  "upload schedule", "when should I post", "content calendar".
---

# Your upload week

API = `python3 ~/.claude/skills/yt-setup/ytapi.py`

1. **When viewers are on**
   - `API audience --days 90`: views by weekday, countries, ages.
   - Hour of day isn't in the API. With Chrome: Studio, Analytics, **Audience**, "When your viewers are
     on YouTube" (times are in the user's local timezone, as Studio shows them). Note the darkest hours.
   - New channel without data: use upload slots from `channel.md` and say it's a starting guess.
2. **What**: `channel.md` (capacity), `ideas.md`, open projects in `~/.claude/youtube/projects/`
   (status in each `project.json`), last `/yt-stats` "try".
   Typical sustainable week: 1 long video + 3-5 Shorts cut from it (or from the last one).
3. **When exactly**: publish 1-2 h *before* the peak so it's processed and picked up. Long video on the
   strongest weekday; Shorts on other days, not within ~24 h of the long video. Keep the same slot week
   to week: consistency beats perfection.
4. **Write `~/.claude/youtube/plan.md`**: a table (day, local time, long/Short, working title, status,
   what's still needed and by when: script, record, edit, thumbnail, description). Use exact dates.
5. Offer: start the first one (`/yt` or `/yt-script`), and schedule uploads via `/yt-publish`
   (`publishAt` in UTC; convert from the user's timezone and show both).
