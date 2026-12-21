---
name: yt
description: >-
  The YouTube producer: runs a video from idea to upload-ready package using the other yt- skills
  (idea, retention lessons, hook, script, titles, thumbnails, description, Shorts, schedule) in one
  project folder, and runs the daily and weekly channel routines. Use for "make my next video",
  "/yt <idea>", "run my channel today", "weekly YouTube routine", "what should I do on my channel".
---

# Producer

Read `~/.claude/youtube/rules.md` first and obey it. If `channel.md` or `voice.md` is missing, run
`/yt-setup` first (it takes ten minutes and every output gets better).

## A. New video: `/yt <idea or nothing>`

Make the project folder (prints its path; every file for this video goes there):

```bash
python3 -c "import sys; sys.path.insert(0, sys.argv[1]); import ytlib; print(ytlib.project(sys.argv[2]))" ~/.claude/skills/yt-setup "working title"
```

Go step by step, showing each result and waiting for the user's pick before the next. Keep a short
checklist in `project.json` (`status`, chosen hook/title/thumbnail) so a later session can resume.

1. **Idea**: none given → `/yt-ideas` (or pick from `~/.claude/youtube/ideas.md`). Agree the one-line
   promise: who it's for and what they get.
2. **Packaging first**: `/yt-title` and a thumbnail concept *before* the script. If you can't
   title it, the idea isn't sharp yet: go back to 1.
3. **Hook**: `/yt-hook` (reads retention notes).
4. **Script**: `/yt-script` with the chosen hook, title and promise.
5. **Humanize**: `/yt-human` on the script.
6. *(User records and edits. Wait. Then ask for the video file.)*
7. **Thumbnails**: `/yt-thumb` from the real footage.
8. **Description, chapters, tags**: `/yt-seo` from the final captions.
9. **Shorts**: `/yt-shorts` (5 clips) to promote it, with Short titles.
10. **Schedule**: `/yt-plan` for the release slot and the Shorts days.
11. **Publish**: `/yt-publish`, only on an explicit yes.
12. After 48 hours and 7 days: `/yt-retention` on it, notes saved for the next one.

For a Short-only idea (no long video): `/yt-hook` → `/yt-script --short` → `/yt-shorts create` → `/yt-title` → `/yt-publish`.

## B. Daily routine: "run my channel today"

1. `/yt-reply`: draft replies to new comments, show them, post only what is approved.
2. Videos published in the last 72 h: quick `ytapi.py video ID` check; flag anything unusual.
3. Anything due today in `~/.claude/youtube/plan.md`.
Report in five lines or less.

## C. Weekly routine

`/yt-stats` → `/yt-retention` on the week's uploads → `/yt-ideas` refresh → `/yt-plan` for next week.
End with: one thing to repeat, one to stop, next video's working title.

Offer (once, not every time) to set B and C up as scheduled tasks. Scheduled runs only draft and
report; anything that posts, uploads or edits waits for the user's yes in chat.
