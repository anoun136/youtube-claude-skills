---
name: yt-human
description: >-
  The humanizer: takes AI tells out of anything the yt- skills write (scripts, titles, descriptions,
  comment replies): stock AI words, filler, em dashes, hidden unicode, "not X but Y" frames, groups of
  three, setup questions, flat sentence rhythm, then scores it and rewrites what still sounds written
  in the user's voice. Use for "humanize this", "this sounds like AI", "make it sound like me", and
  before anything goes out.
---

# Humanize

H = `python3 ~/.claude/skills/yt-human/humanize.py`

1. Save the draft to a file. Scripts and replies are spoken/casual: use `--spoken`.
   ```bash
   $H score draft.txt --spoken            # before
   $H clean draft.txt -o clean.txt --spoken
   $H score clean.txt --spoken            # after
   ```
2. The cleaner only does the mechanical part. Now rewrite by hand every line the score lists:
   - **not-X-but-Y** frames → just say Y.
   - **groups of three** → keep the best one or two items.
   - **setup questions** ("The result?") → state it.
   - **flat rhythm** (under 0.35) → mix very short sentences with longer ones.
   - **repeated openers** → vary.
   - flagged phrases → the user's own words from `voice.md`.
3. Read it once as the user would say it out loud. Anything they wouldn't say, cut. Specific beats
   general: a real number, name or moment over an adjective.
4. Return the clean text plus before/after scores. Aim for 85+.

Word lists are in `words.json` (swap, cut, flag, contract): edit them to fit the user.
