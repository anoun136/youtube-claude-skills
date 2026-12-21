---
name: yt-ideas
description: >-
  Finds video ideas backed by evidence: videos in the niche that beat their own channel's normal
  (age- and format-adjusted outliers), which title shapes over-perform, what people search to find
  this channel, and questions and requests in the user's own comments. Returns ranked ideas with
  the proof behind each. Use for "video ideas", "what should I make next", "what's working in my niche".
---

# Video ideas

API = `python3 ~/.claude/skills/yt-setup/ytapi.py`, OUT = `python3 ~/.claude/skills/yt-ideas/outliers.py`
Work in a temp folder, e.g. `~/.claude/youtube/research/<date>/`.

1. **Channels**: 5-10 similar channels from `channel.md` (ask if none). Include a few *smaller* ones:
   their outliers are the best signal.
2. **Collect** (1-3 quota units per channel):
   ```bash
   API channel-videos @handle --limit 40 --tsv videos.tsv     # once per channel
   ```
   No API → Chrome: each channel's Videos tab (and Shorts tab), at a human pace, into the same TSV
   columns (`channel views title url` is enough).
3. **Rank**: `$OUT videos.tsv --top 15 --md outliers.md`. Open the top 5 (Chrome or `API video ID`) and
   note *why* each worked: the topic, the angle, the packaging.
4. **Your own demand**:
   - `API search-terms --days 90`: searches that already find you (gaps = videos to make).
   - `API comments --days 60 --out /tmp/c.json`: questions and "can you make..." requests;
     plus `~/.claude/youtube/ideas.md` from `/yt-reply`.
   - Your own outliers: `API videos --limit 50` vs your median.
5. **Ideas**: 10, ranked. Each: working title, one-line promise, the evidence (outlier at Nx, search
   term with N views, or N comments asking), format (long/Short), and why it fits *this* channel.
   Borrow the shape of an idea, never someone's script, footage, or thumbnail.
6. Append the chosen ones to `~/.claude/youtube/ideas.md`; offer `/yt` on the top pick.
