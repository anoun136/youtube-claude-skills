---
name: yt-thumb
description: >-
  Makes three test-ready YouTube thumbnails from the user's own footage: scans the video for its
  sharpest, well-lit frames, punches in on the subject, adds four words at most in big outlined
  type, saves 1280x720 under 2 MB, and previews all three at phone size. Optionally sets the
  chosen one via the API on a yes. Use for "make me thumbnails", "thumbnail ideas", "thumbnails to test".
---

# Three thumbnails to test

Needs ffmpeg (`ytapi.py doctor`). TH = `python3 ~/.claude/skills/yt-thumb/thumbs.py`

1. **Concepts first.** From the title and promise, write three *different* concepts (not three
   colours of one idea), e.g. the result / the emotion on a face / before-vs-after / the odd object.
   One focal point each. Text must add what the title doesn't say.
2. **Frames.** `$TH frames video.mp4 --count 12 --out frames`, then **look at `frames/sheet.jpg`**
   (Read the image). Pick a frame per concept: clear face with a real expression, or the result itself.
   Need a specific moment? `python3 ~/.claude/skills/yt-shorts/shorts.py frame video.mp4 --at 4:12 -o f.jpg`.
3. **Make.**
   ```bash
   $TH make frames/frame-02m14s.jpg "IT ACTUALLY WORKED" -o thumb-a.jpg --side left --zoom 1.2 --focus 0.65,0.35
   ```
   `--side` puts words opposite the face; `--zoom/--focus` (0-1, x,y) punch in on the subject; `--color`
   for the last line (yellow default, white first line); `--no-shade` for bright clean frames.
4. **Look at every result** (Read the image). Redo any where text covers a face, the subject is small,
   the frame is busy, or anything matters in the bottom-right corner (YouTube's time badge).
5. **Check.** `$TH check thumb-a.jpg thumb-b.jpg thumb-c.jpg --sheet preview.jpg` and look at
   `preview.jpg`: if a word is unreadable at that size, cut words or enlarge.
6. Hand over: in Studio, video, **Thumbnail, Test & compare**, add all three (YouTube picks by watch
   time share). Or, on the user's explicit yes, set one directly:
   `python3 ~/.claude/skills/yt-setup/ytapi.py thumbnail VIDEO_ID thumb-a.jpg --yes`.

No AI-generated faces or fake scenes of real people. If the user wants an illustrated thumbnail,
say what the frame should show and let them make it.
