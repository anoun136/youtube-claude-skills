---
name: yt-title
description: >-
  Writes ten YouTube titles from 38 proven formulas, renders each the way it is actually cut off on
  a phone home feed, phone search and desktop sidebar, checks YouTube's rules and bait words, ranks
  them and picks three genuinely different ones for Test & compare. Use for "title ideas", "write
  me titles", "what should I call this video", or titles for Shorts.
---

# Ten titles

T = `python3 ~/.claude/skills/yt-title/titlecheck.py`

1. Know the video: the promise, the payoff, the thumbnail idea, who it's for (`channel.md`). Title and
   thumbnail work as a pair: the title should *add* to the thumbnail, not repeat its words.
2. Context, if available:
   - your past titles, to avoid repeats: `python3 ~/.claude/skills/yt-setup/ytapi.py videos --json > /tmp/past.json`
   - search-first topic? `ytapi.py search-terms` shows what people type to find you; use their wording.
   - niche title shapes that over-perform: the bottom of the latest `/yt-ideas` outlier report.
3. `$T formulas` (or `--lever curiosity|fear|aspiration|relief|insider|conflict|search|...`). Pick ten
   formulas that genuinely fit; spread across at least four levers.
4. Write ten titles, one a line, to `titles.txt`. Rules: true to what the video shows; specific beats
   vague (numbers, names, money, time); the key word in the first ~40 characters; one CAPS word at most.
5. `$T check titles.txt --keyword "main phrase" --past /tmp/past.json`. Rewrite everything flagged
   until clean. Look at the "phone search" render: that's what most people see.
6. Rank, best first, with one line on why for the top three. Mark three **different ideas** (not
   rewordings) for Studio's Test & compare. For a Short, keep it under ~40 chars and add nothing
   the first frame doesn't support.
7. Run `/yt-human` on the final three if any sounds machine-written.
