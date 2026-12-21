#!/usr/bin/env bash
# Runs every offline tool on generated footage. No YouTube account needed. macOS (uses `say`) + ffmpeg.
set -euo pipefail
S="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/skills"
T="$(mktemp -d)"; cd "$T"; export YT_HOME="$T/home"
FF="$(python3 -c "import sys; sys.path.insert(0,'$S/yt-setup'); import ffx; print(ffx.FFMPEG or '')")"
[[ -n "$FF" ]] || { echo "ffmpeg missing: brew install ffmpeg-full"; exit 1; }
TXT="Here's the mistake most people make with their first camera. They buy the expensive body and forget the lens. I tested twelve setups over thirty days. The cheapest lens beat a two thousand dollar camera in low light. So what actually matters? Light first, then lens, then body. Here is the twelve dollar fix. A cheap desk lamp, bounced off the wall. That's pretty much it for today."
say -o v.aiff "$TXT"; "$FF" -y -loglevel error -i v.aiff -ar 48000 voice.wav
D=$("${FF%ffmpeg}ffprobe" -v error -show_entries format=duration -of csv=p=0 voice.wav)
"$FF" -y -loglevel error -f lavfi -i "testsrc2=s=1920x1080:r=30:d=$D" -i voice.wav -vf "boxblur=enable='between(t,5,12)':luma_radius=12" -c:v libx264 -preset veryfast -c:a aac -shortest long.mp4
python3 - "$TXT" "$D" "$S" <<'PY'
import sys, re; sys.path.insert(0, sys.argv[3] + '/yt-setup'); import ytlib
s = re.split(r'(?<=[.?])\s+', sys.argv[1]); d = float(sys.argv[2]); tot = sum(map(len, s)); t = 0; c = []
for x in s: dd = d * len(x) / tot; c.append((t, t + dd, x)); t += dd
ytlib.write_srt(c, 'talk.srt')
open('curve.txt', 'w').write('\n'.join(f'0:{i:02d} {100 - i * 1.2 - (15 if i > 12 else 0):.0f}%' for i in range(0, 33, 3)))
open('titles.txt', 'w').write('The $12 Fix That Beat My $2,000 Camera\nSTOP BUYING CAMERAS NOW!!\n')
open('draft.txt', 'w').write("In today's fast-paced world, it's important to note that lighting is crucial. Let's dive in.\n")
PY
run() { echo; echo "== $*"; "$@"; }
run python3 "$S/yt-retention/retention.py" drops curve.txt --srt talk.srt --top 2
run python3 "$S/yt-title/titlecheck.py" check titles.txt --keyword "camera" || true
run python3 "$S/yt-human/humanize.py" score draft.txt --spoken
run python3 "$S/yt-thumb/thumbs.py" frames long.mp4 --count 4 --out frames
F=$(ls frames/frame-*.jpg | head -1)
run python3 "$S/yt-thumb/thumbs.py" make "$F" "LIGHT BEATS LENS" -o thumb.jpg
run python3 "$S/yt-thumb/thumbs.py" check thumb.jpg
run python3 "$S/yt-shorts/shorts.py" cut long.mp4 --start 0:00 --end 0:15 --srt talk.srt --hook "THE \$12 FIX" -o short.mp4
mkdir -p media; cp frames/*.jpg media/; printf "Stop buying cameras.\nBuy a lamp.\n" > lines.txt
run python3 "$S/yt-shorts/shorts.py" create --script lines.txt --media media --say -o made.mp4
run python3 "$S/yt-shorts/shorts.py" check short.mp4 made.mp4
echo; echo "ALL OK. Outputs in $T"
