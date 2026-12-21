---
name: yt-seo
description: >-
  Writes a YouTube description with searchable chapters, tags and hashtags from the real
  transcript, using the phrases people actually type (from the channel's own search-term data and
  YouTube's suggestions), checks it against YouTube's rules, and can apply it to a live video via
  the API on a yes. Use for "write my description", "add chapters", "YouTube SEO", "tags for this video".
---

# Description, chapters, tags

SEO = `python3 ~/.claude/skills/yt-seo/seocheck.py`, API = `python3 ~/.claude/skills/yt-setup/ytapi.py`

1. **Search phrases.** One main phrase + 2-3 secondary, in the words viewers use:
   - `API search-terms --days 90`: what already brings people to this channel.
   - With Chrome connected: type the topic into YouTube's search box and note the suggestions.
   - Match the title's main phrase.
2. **Transcript.** `API captions VIDEO_ID --out talk.srt` (after upload) or the editor's .srt, or the
   script's timestamps. `$SEO outline talk.srt --every 30` shows it in blocks to place chapters.
3. **Description** (save `description.txt`):
   - Lines 1-2 (above "...more", shown in search): the main phrase inside a sentence a person would say,
     plus why to watch. No link first.
   - A short paragraph on what's covered, secondary phrases used naturally once each.
   - Chapters: `0:00` first, ≥ 3, each ≥ 10 s, named what a viewer would search ("Fixing the sag"
     not "Part 2").
   - Links the user gives (never invented), then 2-3 hashtags at the end.
4. **Tags** (`tags.txt`): main phrase, variants, common misspellings, the brand/product names shown.
5. **Check and fix until clean:**
   ```bash
   $SEO description description.txt --length 12:48 --words "main phrase, second, third"
   $SEO tags tags.txt
   ```
6. `/yt-human` on the description, then hand over to paste in Studio, or:
   - **Live video, on the user's yes**: `$SEO meta --title "..." --description description.txt --tags tags.txt -o meta.json`
     then `API update-meta VIDEO_ID --meta meta.json --yes` (old details are backed up first).
   - **New upload**: pass `meta.json` to `/yt-publish`.
