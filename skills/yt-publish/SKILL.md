---
name: yt-publish
description: >-
  Uploads a finished video or Short to YouTube through the official API with its title,
  description, tags, thumbnail, category, made-for-kids and altered/synthetic-content settings, as
  private, unlisted or scheduled. Always shows the full package and waits for an explicit yes
  before uploading. Use for "upload this", "publish my video", "schedule this Short".
---

# Publish

API = `python3 ~/.claude/skills/yt-setup/ytapi.py`, SEO = `python3 ~/.claude/skills/yt-seo/seocheck.py`

1. **Package** (from the project folder): video file, title (`/yt-title`), `description.txt` + `tags.txt`
   (`/yt-seo`), thumbnail (`/yt-thumb`, long videos), slot (`/yt-plan`). Missing pieces → make them first.
2. **Checks**: video plays (`python3 ~/.claude/skills/yt-shorts/shorts.py check file.mp4` for Shorts),
   `$SEO description ...` clean, thumbnail checked. Ask the two questions YouTube requires an answer to:
   - Made for kids? (legal requirement, COPPA; default no only if the user confirms)
   - Realistic altered or synthetic content (AI voice/faces/scenes that look real)? If yes it must be disclosed.
3. **Meta**:
   ```bash
   $SEO meta --title "..." --description description.txt --tags tags.txt --category 22 \
     --privacy private --publish-at 2027-01-08T14:00:00Z --thumbnail thumb-a.jpg [--synthetic] [--kids] -o meta.json
   ```
4. **Show the package and ask**: file, length, title, first 2 lines of description, thumbnail,
   privacy, publish time in the user's timezone and UTC, kids, synthetic. "Upload this now?"
5. **Only after a clear yes**: `API upload video.mp4 --meta meta.json --yes`. Report the link and status.
   - Google locks uploads from unaudited API apps to **private**: if so, tell the user to switch
     visibility (or schedule) in Studio. That's expected, not an error.
   - Custom thumbnails need a phone-verified channel.
   - Quota: an upload costs ~1,600 of the 10,000 daily units.
6. No API → hand over the package and walk the user through Studio's upload dialog; never sign in for them.
7. Update `project.json` status to `published` / `scheduled` and add the follow-ups: `/yt-retention` at 48 h and 7 days.
