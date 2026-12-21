<p align="center">
  <img src="assets/banner.svg" alt="YouTube Autopilot: 15 Claude Code skills that grow your channel" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Claude_Code-skills-6A2BE0?style=for-the-badge&logo=anthropic&logoColor=white" alt="Claude Code skills">
  <img src="https://img.shields.io/badge/YouTube-Data_%2B_Analytics_API-FF0000?style=for-the-badge&logo=youtube&logoColor=white" alt="YouTube API">
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/ffmpeg-video-007808?style=for-the-badge&logo=ffmpeg&logoColor=white" alt="ffmpeg">
  <img src="https://img.shields.io/badge/license-MIT-FFE14D?style=for-the-badge" alt="MIT license">
</p>

<h3 align="center">🎬 Your channel's research team, writer, editor and community manager, living in Claude Code.</h3>

<p align="center">
  Find ideas that are already winning · write scripts in your voice · make Shorts with a free AI narrator ·
  reply to every comment (funny by default) · learn from your own retention data.<br>
  <b>🔒 Nothing is posted, uploaded or changed on your channel until you say yes.</b>
</p>

---

## ✨ What's inside

| | Skill | Command | What you get |
|:-:|---|---|---|
| 🧭 | **Producer** | `/yt` | One command from idea to upload-ready video, plus daily and weekly channel routines. |
| ⚙️ | **Setup** | `/yt-setup` | Health check, channel profile, your voice, your rules, and the YouTube API connection. |
| 💡 | **Ideas** | `/yt-ideas` | Videos beating their own channel's average in your niche, the title shapes that win, and what your viewers ask for. |
| ✍️ | **Script** | `/yt-script` | Full script in your voice with timestamps, B-roll and on-screen text. Learns from where viewers left before. |
| 🪝 | **Hook** | `/yt-hook` | Three openings for the first 15 seconds, with exactly what's on screen in second one. |
| 🏷️ | **Title** | `/yt-title` | Ten titles from 38 formulas, previewed the way phones and desktop cut them off. |
| 🖼️ | **Thumbnail** | `/yt-thumb` | Three thumbnails from your sharpest frames: 1280×720, under 2 MB, with a phone-size preview. |
| 📱 | **Shorts** | `/yt-shorts` | Vertical Shorts from long videos or from scratch: free AI voice, word-by-word captions, fast cuts, progress bar. |
| 🔎 | **SEO** | `/yt-seo` | Description, chapters, tags and hashtags from what people actually search, checked against YouTube's rules. |
| 💬 | **Reply** | `/yt-reply` | Funny, on-point reply drafts for every comment (sincere on sensitive ones). Posts only what you approve. |
| 📉 | **Retention** | `/yt-retention` | Finds the exact second people stop watching, and why. |
| 📊 | **Stats** | `/yt-stats` | Your week in numbers: what moved, what to repeat, what to stop. |
| 🗓️ | **Plan** | `/yt-plan` | Your upload week, timed to when your viewers are online. |
| 🧑‍🎤 | **Humanizer** | `/yt-human` | Strips AI tells from anything written, then scores it. |
| 🚀 | **Publish** | `/yt-publish` | Uploads or schedules with all metadata and thumbnail, only on your yes. |

---

## 🚀 Install in 2 minutes

**You need:** 🖥️ the Claude desktop app (Code tab) or the `claude` CLI · 🐍 Python 3.9+ · 🎞️ ffmpeg

**1️⃣ Get the skills**

```bash
git clone https://github.com/anoun136/youtube-claude-skills.git ~/youtube-claude-skills
```

```bash
bash ~/youtube-claude-skills/install.sh
```

> 💡 Or paste this repo's link into a Claude Code chat and say **"install these skills"**.

**2️⃣ Install ffmpeg** (for thumbnails and Shorts)

| 🍎 Mac | 🪟 Windows | 🐧 Linux |
|---|---|---|
| `brew install ffmpeg-full` | `winget install ffmpeg` | `sudo apt install ffmpeg` |

> On a Mac use `ffmpeg-full`: the plain formula can't draw text or burn in captions. The scripts find it automatically.

**3️⃣ Optional: free AI narrator** (for faceless Shorts)

Ask Claude to *"set up the Kokoro voice"*. It installs [Kokoro](https://github.com/thewh1teagle/kokoro-onnx) (Apache-2.0,
about 400 MB, runs offline, allowed on monetized channels) into `~/.claude/youtube/tts/`.

**4️⃣ Check it works** (no YouTube account needed)

```bash
bash ~/youtube-claude-skills/tests/selftest.sh
```

✅ Ends with `ALL OK`.

**5️⃣ Connect your channel:** open a **new** Code chat and type `/yt-setup`. Claude builds your channel
profile, voice and rules, then walks you through a free Google Cloud login (about 10 minutes).
🔐 You sign in to Google yourself; Claude never sees your password.

---

## 🎯 Everyday use

| 🗣️ You say | ⚡ What happens |
|---|---|
| `/yt` a video about budget lighting | Idea → titles → hook → script → thumbnails → description → Shorts → schedule, in one project folder. |
| `/yt-shorts` make a Short about octopus hearts | Script → AI voice → images → vertical video with synced captions. |
| `/yt-reply` | A table of funny reply drafts. Approve all, some, or edit; only those get posted. |
| `/yt-retention` | Where people left your last videos and why, saved for your next script. |
| run my channel today | Comment drafts, fresh-upload check and today's plan in five lines. |
| weekly YouTube routine | Stats → retention → new ideas → next week's plan. |

⏰ You can schedule the daily and weekly routines. Scheduled runs only draft and report.

---

## 🛡️ Safe by design

- ✋ Every write action (reply, upload, edit, thumbnail) refuses to run until you approve it in chat.
- 🚫 There is no command to delete, hide, report or block anything.
- 📒 A reply ledger stops anyone getting answered twice.
- 💾 Video details are backed up before any edit.
- 🔑 Your Google token stays on your machine with owner-only permissions.
- 😄 Funny replies have guardrails: laugh with people, never at them; answer first, joke second; sincere on sensitive topics.

---

## 🗂️ Files

```
skills/
  yt/              🧭 producer (pipeline + routines)
  yt-setup/        ⚙️ ytapi.py (YouTube API), ytlib.py, ffx.py, templates/
  yt-shorts/       📱 shorts.py (video builder), tts.py (Kokoro AI voice)
  yt-<skill>/      SKILL.md + its script
assets/            🎨 banner
install.sh  uninstall.sh  tests/selftest.sh
```

📁 Your own data lives in `~/.claude/youtube/` (profile, voice, rules, notes, projects, login token). It is never stored in this repo.

## 🔄 Update · 🗑️ Uninstall

```bash
cd ~/youtube-claude-skills && git pull && bash install.sh
```

```bash
bash ~/youtube-claude-skills/uninstall.sh
```

Add `--data` to uninstall to also delete your profile, notes and Google login token.

## 👥 For teammates

Everyone installs on their own machine and connects their **own** channel; nothing is shared between installs.
To share a house style, commit an edited `skills/yt-setup/templates/rules.md` or `voice.md` here.

---

<p align="center">Made with 💜 for creators · MIT License</p>
