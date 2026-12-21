---
name: yt-reply
description: >-
  Reads new comments across the channel, groups them (questions, praise, feedback, video requests,
  criticism, spam), drafts a funny, on-point reply to each worth answering in the user's voice and per their
  rules.md (sincere instead on sensitive comments), shows every draft for approval, and posts exactly the approved ones via the API (or
  Studio through Chrome). Never deletes, hides or moderates. Use for "reply to my comments",
  "answer my YouTube comments", "what are people saying", "comment inbox".
---

# Reply to comments

API = `python3 ~/.claude/skills/yt-setup/ytapi.py`. Read `~/.claude/youtube/rules.md` and `voice.md` first.

## 1. Collect
```bash
API comments --unreplied --days 14 --out ~/.claude/youtube/inbox.json
```
(Already-answered comments and anything in the reply ledger are skipped automatically.)
No API → Chrome: studio.youtube.com, **Comments**, Published, filter "I haven't responded"; read at a
human pace and write the same fields into `inbox.json` by hand.

## 2. Sort
Set `"group"` on every item: `question`, `praise`, `feedback`, `request` (video idea), `criticism`,
`skip` (spam, emoji-only, scams, hostile, or topics rules.md excludes).

## 3. Draft
Write `"reply"` for each non-skip item, in the user's voice. **Default tone is funny** (unless
`rules.md` under "Reply tone" says otherwise): every reply should make the reader smile.

### Funny, done right
- **Laugh with them, never at them.** The joke is on the situation, the video, the creator
  (self-deprecating works best), or a shared struggle. Never on the commenter's looks, spelling,
  English, age, country, or question.
- **Answer first, joke second** for real questions: a correct, useful answer, then the punchline
  (or a joke that *is* the answer). A funny non-answer to a real question is a fail.
- **Riff on what they actually wrote.** The best reply only works under that comment: pick up their
  word, exaggerate it, call back to a moment in the video. Generic jokes ("lol same") are filler.
- Tools that work in a reply: playful exaggeration, deadpan understatement, a callback to the video,
  self-roast, an absurd specific detail, a fake-serious tone, a light pun (one, max). Rotate them:
  no two replies in a batch use the same joke type or opening.
- Short: 1-2 sentences, ~25 words. Timing matters: punchline at the end. One emoji at most, only if
  `voice.md` allows.
- **Read the room — switch to warm and sincere, no jokes** when the comment mentions grief, illness,
  mental health, money trouble, a real complaint about something that hurt them, or anything
  political, religious or tragic. Kindness beats a laugh every time.
- Criticism: disarm with self-deprecation, then take the point seriously; if they're right, say so.
- Praise: a funny thank-you plus, sometimes, a question back (replies get more replies).
- Requests: a playful "noted" with no promises; add the idea to `~/.claude/youtube/ideas.md`.
- Don't know the answer → leave the reply empty and set `"note": "needs you"`. Never guess facts,
  prices, dates, or medical/legal/money advice, even as a joke.
- No links unless rules.md allows; no promises; never claim to be the human creator if sincerely asked.
- Run `/yt-human` over the drafts (they must not read like AI), then reread each joke: if it needs
  explaining or could be read as mean, rewrite or drop it.

Example (commenter: "I watched this at 3am instead of sleeping"):
> Bold of you to trust a man who films at 3am for sleep advice. Go to bed. (After the next video.)

## 4. Approve
Show one compact table: #, group, author, comment (trimmed), draft. List skipped items separately with
the reason (and flag anything abusive or scammy for the user to moderate themselves). Ask the user to
approve: all / by numbers / with edits. Set `"approved": true` only on what they approved, applying
their edits verbatim.

## 5. Post (only after that yes)
```bash
API reply --drafts ~/.claude/youtube/inbox.json --yes
```
Posts slowly, records each in `~/.claude/youtube/replied.json` so nothing is ever answered twice.
Chrome path: post the approved ones one by one in Studio. Hearting has no API: do it in Studio
through Chrome if the user wants, only for the comments they name.

Report: posted N, skipped N, waiting on you N (with the "needs you" questions).
