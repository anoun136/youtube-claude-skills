---
name: yt-hook
description: >-
  Writes three different openings for the first 15 seconds of a YouTube video (or the first 2
  seconds of a Short), each with exactly what is on screen in the first second, built to confirm
  the title and thumbnail's promise, and checked against the channel's own retention data. Use for
  "write me a hook", "intro for my video", "how should I open this".
---

# Three openings

1. Get the title, thumbnail idea and the payoff. The hook's job: in seconds, prove this is the video
   the title promised, then raise a question only the rest of the video answers.
2. Read `~/.claude/youtube/retention-notes.md`. If any recent curve (`curve.txt` in project folders)
   shows under 55% left at 0:30, the opening is the main fix: say so.
3. Write **three** openings in the user's voice (`voice.md`), ~40 spoken words / 15 s each (Short:
   one sentence, ≤ 2 s to the point), each a different type:
   - **Result first**: show the end result, then "here's how".
   - **Problem first**: the viewer's pain in their words, then the turn.
   - **Moment first**: open mid-action on the most interesting moment, explain after.
   - (alternatives if they fit better: **Contrarian** "everyone says X, it's wrong"; **Stakes** what
     goes wrong if they don't know this.)
4. For each give: the **first-second frame** (what is literally on screen: face + object, the result,
   before/after), on-screen text (≤ 5 words), the spoken words, and the **open loop** it creates.
5. Recommend one, with a line on why, tied to this channel's data when you have it.

Banned in the first 15 s: "hey guys", "welcome back", "in today's video", "before we start",
channel intros, sponsor reads, asking to subscribe, and any promise the video doesn't keep.
