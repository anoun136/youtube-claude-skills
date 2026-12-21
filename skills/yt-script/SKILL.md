---
name: yt-script
description: >-
  Writes a complete YouTube script in the user's own voice with timestamps, B-roll and on-screen
  text cues, built around retention: reads the retention notes first and avoids every spot where
  past viewers left, and plans re-hooks through the video. Also writes 15-60 s Short scripts
  (--short). Use for "write my next video", "script for a video about...", "turn this into a script".
---

# Write the script

## Before writing
1. Read `~/.claude/youtube/voice.md`, `channel.md`, `rules.md`. Missing voice or channel → `/yt-setup` step 2.
2. Read `~/.claude/youtube/retention-notes.md` and run
   `python3 ~/.claude/skills/yt-retention/retention.py patterns`. List the 1-3 habits this script must avoid.
3. Pin down with the user: title (or `/yt-title`), thumbnail idea, the promise in one sentence, target
   length (from channel.md), and the facts/steps/stories that are **theirs**. Ask for what's missing:
   you can structure and phrase, but results, numbers and stories must come from the user.

## Structure (long video)
| part | time | job |
|---|---|---|
| Hook | 0:00-0:15 | from `/yt-hook`: confirm the click, show the stakes or the result |
| Setup | to ~0:45 | why this matters to *them*; one line of credibility at most; a reason to stay to the end ("the third one is the one nobody uses") |
| Body | sections | best-but-one point first, strongest last. Each section: claim → proof/demo → so-what. |
| Re-hooks | every 60-90 s | a pattern break: open a new loop, a visual change, a question, a "but". |
| Payoff | | deliver the promise in full. No "that's it" before it. |
| End | ≤ 20 s | one ask, then point to one specific next video (end screen). Stop. |

Write it at about 150 spoken words a minute (ask if they talk faster). Spoken English: contractions,
short sentences, "you". Mark visuals in `[B-ROLL: ...]`, on-screen text in `[TEXT: ...]`, cuts in `[CUT]`.
Timestamp every section start.

## Short (`--short`)
15-45 s, one idea. Line 1 is the hook *and* the first frame. No intro, no "subscribe". Last line should
loop into the first if it can. One line per caption beat; save as `lines.txt` too, ready for
`/yt-shorts create`.

## After writing
1. Run `/yt-human` on it in spoken mode.
2. Read-aloud check: no sentence over ~25 words, no paragraph without a reason to keep watching.
3. Top of the file: "Avoided from retention notes: ..." with each habit and where you dodged it.
4. Save as `script.md` in the project folder (`/yt` makes it) and offer `/yt-title`, `/yt-thumb`, `/yt-seo`.

Never invent numbers, results, quotes or personal stories. Leave `[YOUR NUMBER]`, `[YOUR STORY: ...]`
placeholders and list them at the end for the user to fill.
