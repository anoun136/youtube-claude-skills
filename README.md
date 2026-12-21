# YouTube skills for Claude Code

Fifteen Claude Code skills that run a YouTube channel with you: research, scripts, hooks, titles,
thumbnails, Shorts, SEO, comment replies, analytics, scheduling and uploads.

**Nothing gets posted, uploaded or changed on your channel until you say yes in chat.**

| skill | command | what it does |
|---|---|---|
| Producer | `/yt` | Takes a video from idea to upload-ready in one project folder, and runs the daily and weekly routines. |
| Setup | `/yt-setup` | Health check, channel profile, your voice, operating rules, and the YouTube API connection. |
| Script | `/yt-script` | The whole script in your voice, with timestamps, B-roll cues and re-hooks. It reads your retention habits first. Also writes Shorts scripts. |
| Hook | `/yt-hook` | Three openings, each with the first-second frame, on-screen text and the open loop. Graded against your own 0:30 retention. |
| Title | `/yt-title` | Ten titles from 38 formulas, shown as phone home, phone search and desktop actually cut them. Three different ideas picked for Test & compare. |
| Thumbnail | `/yt-thumb` | Picks your footage's sharpest, best-lit frames, punches in, adds bold text, outputs 1280x720 under 2 MB, and makes a phone-size preview. |
| Shorts | `/yt-shorts` | Five Shorts per long video, picked from real rewatch spikes. Face crop or blurred-background framing, captions in word chunks, hook text, -14 LUFS audio. It can also build faceless Shorts from a script and your media. |
| SEO | `/yt-seo` | Description, chapters, tags and hashtags built from the terms people search to find you. Checked against YouTube's rules, and applied to a live video on your yes. |
| Reply | `/yt-reply` | Sorts new comments and drafts **funny**, on-point replies in your voice (sincere ones on sensitive comments). Posts only the replies you approve, and never answers anyone twice. |
| Retention | `/yt-retention` | Pulls the exact 100-point retention curve and compares it with similar videos. Finds the drops and rewatches, names the cause, and finds patterns across videos. |
| Ideas | `/yt-ideas` | Outliers beating their own channel's normal (adjusted for age and format), title shapes that win in your niche, your search terms and comment requests. |
| Stats | `/yt-stats` | Your period against the one before: format split, traffic sources, every video. Ends with repeat, stop and try. |
| Plan | `/yt-plan` | Your upload week, timed to when your viewers are on, with every prep step dated. |
| Humanizer | `/yt-human` | Removes AI tells: stock words, filler, dashes, hidden characters, "not X but Y", groups of three, flat rhythm. Gives a score and a rewrite list. |
| Publish | `/yt-publish` | Uploads through the API with all metadata, thumbnail, the made-for-kids answer and the AI-content disclosure. Private or scheduled, only on your yes. |

---

## Install (about 2 minutes)

You need: the **Claude desktop app, Code tab** (or the `claude` CLI), **Python 3.9+** (no packages),
and **ffmpeg** for thumbnails and Shorts.

### 1. Get the skills

```bash
git clone https://github.com/anoun136/youtube-claude-skills.git ~/youtube-claude-skills
```

```bash
bash ~/youtube-claude-skills/install.sh
```

This copies the 15 skill folders into `~/.claude/skills/` and runs a health check.
Or just paste this repo's link into a Claude Code chat and say **"install these skills"**.

### 2. Install ffmpeg (for `/yt-thumb` and `/yt-shorts`)

| system | command |
|---|---|
| Mac | `brew install ffmpeg-full` (the plain `ffmpeg` formula can't draw text or burn in captions; the scripts find `ffmpeg-full` automatically) |
| Windows | `winget install ffmpeg` |
| Linux | `sudo apt install ffmpeg` |

### 3. Optional: check everything works

```bash
bash ~/youtube-claude-skills/tests/selftest.sh
```

It generates a test video, then runs the retention, title, humanizer, thumbnail and Shorts tools on it.
It ends with `ALL OK`. No YouTube account needed. On a Mac it uses `say` for the test voice.

### 4. Set up your channel

Open a **new** Code chat and type:

```
/yt-setup
```

Claude will:
1. Run the health check.
2. Build your **channel profile**, **voice** (from 2-3 of your real scripts or transcripts) and
   **operating rules** in `~/.claude/youtube/`. The rules say what Claude may do alone, what needs your
   yes, and your reply tone (funny by default).
3. Walk you through connecting the **YouTube API**. It's free, takes about 10 minutes, and gives exact
   retention, comments, stats and uploads. You create a Google Cloud OAuth "Desktop app" client, save
   it as `~/.claude/youtube/client_secret.json`, and sign in to Google **yourself** in the browser.
   Claude never sees your password.

Without the API, the skills fall back to reading YouTube Studio through **Claude in Chrome**
(Customize → Connectors → Chrome, signed in to YouTube).

### Update later

```bash
cd ~/youtube-claude-skills && git pull && bash install.sh
```

Your data in `~/.claude/youtube/` is never touched by updates.

### Uninstall

```bash
bash ~/youtube-claude-skills/uninstall.sh
```

Add `--data` to also delete your profile, notes and Google login token.

---

## Everyday use

| you say | what happens |
|---|---|
| `/yt` a video about budget lighting | Idea → titles → hook → script → (you record) → thumbnails → description → Shorts → schedule → upload. Step by step, in one project folder. |
| `/yt-reply` | Funny reply drafts for every new comment, shown as a table. Approve all, some, or edit; only those get posted. |
| `/yt-retention` | Where people left your last videos and why, saved as notes your next script avoids. |
| `/yt-shorts` with `long.mp4` | Five vertical Shorts with captions, cut from the moments people rewatched. |
| run my channel today | Comment drafts, a check on fresh uploads, and today's plan, in five lines. |
| weekly YouTube routine | Stats, then retention, then new ideas, then next week's plan. |

You can schedule the daily and weekly routines (ask Claude to "schedule this every morning").
Scheduled runs only draft and report. Posting still waits for your yes.

## Safety by design
- Every write command (`reply`, `upload`, `update-meta`, `thumbnail`) refuses to run without `--yes`,
  and Claude only adds it after you approve in chat.
- There is no command to delete, hide, report or block anything.
- A reply ledger (`~/.claude/youtube/replied.json`) stops anyone getting answered twice.
- Video details are backed up before any edit.
- The Google token is stored with owner-only permissions and never leaves your machine, except to Google.
- Funny replies have guardrails: Claude laughs with people, never at them, answers real questions
  first, and drops the jokes on sensitive comments.

## Files

```
skills/
  yt/              producer (pipeline + routines)
  yt-setup/        ytapi.py (YouTube Data + Analytics API), ytlib.py, ffx.py, templates/
  yt-<skill>/      SKILL.md + its script
install.sh  uninstall.sh  tests/selftest.sh
```

Your data lives in `~/.claude/youtube/`: channel.md, voice.md, rules.md, retention-notes.md, ideas.md,
plan.md, stats/, projects/, and the OAuth token. It isn't stored in this repo.

## For teammates
Each person installs it on their own machine and connects their **own** channel. Nothing is shared
between installs. To share house style, commit an edited `skills/yt-setup/templates/rules.md` or
`voice.md` here; new installs start from those templates.

## Credits
Inspired by [pedrambuilds/youtube-agent-skill](https://github.com/pedrambuilds/youtube-agent-skill)
(MIT). This version was rewritten around the official YouTube APIs and adds the producer, setup,
publish, from-scratch Shorts and safety layers.

MIT License.
