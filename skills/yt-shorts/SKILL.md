---
name: yt-shorts
description: >-
  Makes YouTube Shorts: cuts the five strongest moments out of a long video (using real rewatch
  spikes from the retention curve when connected), reframes to 1080x1920 (face crop or blurred
  background for screen recordings), burns in bold word-chunk captions and a hook line, normalises
  audio; or builds a faceless Short from a script plus images/clips with voiceover. Use for
  "make Shorts from this video", "clip my video", "turn this into Shorts", "make a Short about...".
---

# Shorts

Needs ffmpeg with libass (`ytapi.py doctor`). SH = `python3 ~/.claude/skills/yt-shorts/shorts.py`

## A. Five Shorts from a long video

1. **Files**: the video file and its captions. With the API: `ytapi.py captions VIDEO_ID --out talk.srt`
   and `ytapi.py retention VIDEO_ID --out curve.txt`. Otherwise an .srt from Studio/editor or the pasted
   "Show transcript" text.
2. **Shortlist**: `$SH candidates talk.srt --curve curve.txt --top 10`. Rewatch spikes are the strongest
   evidence a moment works. Then read `$SH lines talk.srt` around them yourself.
3. **Pick five**, 20-58 s, each standing alone: claim + proof, a surprise, a mistake + fix, a strong
   opinion, a 3-step how-to. Starts on its first strong sentence (never "so", "and", "anyway"); ends on
   a payoff, ideally one that loops into the start. Show times + a one-line reason + a hook line
   (≤ 6 words) for each; let the user change them.
4. **Cut**:
   ```bash
   $SH cut long.mp4 --start 4:12 --end 4:58 --srt talk.srt --hook "THE \$12 FIX" -o short-1.mp4
   ```
   `--mode crop --x 0.35` for talking heads off-centre; `--mode blur` for screen recordings, slides,
   gameplay, wide shots; `--words 2` for faster captions.
5. **Look** at a frame of each: `$SH frame short-1.mp4 --at 0:02 -o f1.jpg` (Read it). Fix crops that cut
   the face or captions sitting on the subject.
6. **Check** `$SH check short-*.mp4`, then a title for each (`/yt-title`, short form) and a one-line
   description with 2 hashtags. Upload via `/yt-publish` on a yes, or the user uploads.

## B. A Short from a script (no long video)

1. Script: `/yt-script --short` → `lines.txt` (one caption beat per line).
2. Media: ask for a folder of their own clips/photos (or footage they have rights to), named in order.
3. Voice, either:
   - **Kokoro AI voice (free, offline, Apache-2.0)**, exact caption timing per line:
     ```bash
     python3 ~/.claude/skills/yt-shorts/tts.py lines.txt -o voice.wav --voice af_heart
     $SH create --script lines.txt --media media/ --voice voice.wav --voice-srt voice.srt --hook "STOP DOING THIS" -o short.mp4
     ```
     The channel's voice is set in `channel.md` ("Narration voice"); `tts.py --list` shows all voices. Installed in
     `~/.claude/youtube/tts/` (venv + kokoro-v1.0.onnx + voices-v1.0.bin from the kokoro-onnx GitHub release).
   - **The user's own recording**: `--voice take.m4a` (timed by line length, or exactly with `--voice-srt`).
   - `--say` (macOS) is a scratch track for timing only.
4. Look at frames, check, title, as in A.

If the Short uses realistic AI-generated or altered footage/voice, tell the user it must be disclosed
(`/yt-publish` sets "altered or synthetic content"). Music: only tracks they have rights to (YouTube
Audio Library is safe).
