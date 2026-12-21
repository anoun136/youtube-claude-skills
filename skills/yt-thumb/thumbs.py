#!/usr/bin/env python3
"""thumbs.py - thumbnails from your own footage: sharpest frames, bold words, YouTube-ready files.

  python3 thumbs.py frames video.mp4 [--count 12] [--out frames]
      Samples ~5x count moments, scores each for sharpness (edge density) and exposure, keeps the best
      `count` spread across the video, and writes frames/sheet.jpg (all of them on one page, to look at).
  python3 thumbs.py make frame.jpg "FOUR WORDS MAX" -o thumb-a.jpg [--side left|right|top]
      [--color "#FFE600"] [--zoom 1.15] [--focus 0.5,0.4] [--no-shade] [--font path.ttf]
      Crops to 1280x720 (zoom/focus to punch in on a face), lifts contrast and colour, shades the text
      side, and sets the words big with a thick outline. Keeps text out of the bottom-right corner,
      where YouTube draws the video length.
  python3 thumbs.py check a.jpg b.jpg c.jpg [--sheet preview.jpg]
      1280x720, 16:9, JPG/PNG, under 2 MB; and a phone-size preview sheet (how they look in a feed).
Needs ffmpeg. Sends nothing anywhere.
"""
import argparse
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'yt-setup'))
import ffx  # noqa: E402
import ytlib  # noqa: E402

W, H = 1280, 720


def frames(a):
    ffx.need()
    info = ffx.probe(a.video)
    dur = info['duration']
    if dur <= 0:
        sys.exit('cannot read video length')
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    n = a.count * 5
    lo, hi = dur * 0.03, dur * 0.97
    times = [lo + (hi - lo) * i / max(n - 1, 1) for i in range(n)]
    scored = []
    for i, t in enumerate(times):
        sharp = ffx.frame_stat(a.video, t, 'scale=480:-2,format=gray,edgedetect=low=0.08:high=0.25')
        light = ffx.frame_stat(a.video, t, 'scale=160:-2')
        if sharp is None or light is None:
            continue
        score = sharp * (1.0 if 45 <= light <= 200 else 0.4)
        scored.append((score, t, sharp, light))
        print(f'\rscanning {i + 1}/{n}', end='', file=sys.stderr, flush=True)
    print(file=sys.stderr)
    gap = dur / (a.count * 2)
    keep = []
    for s in sorted(scored, reverse=True):
        if all(abs(s[1] - k[1]) >= gap for k in keep):
            keep.append(s)
        if len(keep) == a.count:
            break
    keep.sort(key=lambda k: k[1])
    names = []
    for s, t, sharp, light in keep:
        m, sec = int(t // 60), int(t % 60)
        name = out / f'frame-{m:02d}m{sec:02d}s.jpg'
        ffx.run(['-ss', f'{t:.2f}', '-i', a.video, '-frames:v', '1', '-q:v', '2', name])
        names.append(name)
        print(f'{name}  sharp {sharp:.1f}  light {light:.0f}')
    if names:
        cols = 4
        rows = (len(names) + cols - 1) // cols
        inputs = []
        for nme in names:
            inputs += ['-i', nme]
        parts = ''.join(f'[{i}:v]scale=320:180:force_original_aspect_ratio=increase,crop=320:180,'
                        f'drawtext=fontfile=\'{ffx.font()}\':text=\'{nme.stem[6:]}\':x=6:y=6:fontsize=18:'
                        f'fontcolor=white:borderw=2[v{i}];' for i, nme in enumerate(names))
        pad = cols * rows - len(names)
        for j in range(pad):
            parts += f'color=black:s=320x180:d=1[p{j}];'
        tiles = ''.join(f'[v{i}]' for i in range(len(names))) + ''.join(f'[p{j}]' for j in range(pad))
        ffx.run(inputs + ['-filter_complex', parts + tiles + f'xstack=inputs={cols * rows}:layout=' +
                          '|'.join(f'{(i % cols) * 320}_{(i // cols) * 180}' for i in range(cols * rows)),
                          '-frames:v', '1', out / 'sheet.jpg'])
        print(f'\ncontact sheet -> {out / "sheet.jpg"}  (look at it, then pick 3 frames that say different things)')


def split_lines(text, maxc=12):
    words, lines, cur = text.split(), [], ''
    for w in words:
        if cur and len(cur) + 1 + len(w) > maxc:
            lines.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    lines.append(cur)
    if len(lines) > 2:
        half = (len(words) + 1) // 2
        lines = [' '.join(words[:half]), ' '.join(words[half:])]
    return lines


def make(a):
    ffx.need()
    words = a.text.strip()
    if len(words.split()) > 5:
        print('warning: more than 4-5 words is hard to read at phone size', file=sys.stderr)
    fx, fy = (float(v) for v in a.focus.split(','))
    z = max(1.0, a.zoom)
    zw, zh = int(W * z) // 2 * 2, int(H * z) // 2 * 2
    vf = [f'scale={zw}:{zh}:force_original_aspect_ratio=increase',
          f'crop={W}:{H}:(iw-{W})*{fx}:(ih-{H})*{fy}',
          'eq=contrast=1.10:saturation=1.30:brightness=0.02', 'unsharp=5:5:0.8']
    lines = split_lines(words.upper() if not a.keep_case else words)
    longest = max(len(l) for l in lines) or 1
    box_w = W * (0.58 if a.side in ('left', 'right') else 0.86)
    size = int(min(190, box_w / (0.66 * longest), (H * 0.62) / len(lines) / 1.05))
    if not a.no_shade:
        if a.side == 'left':
            vf.append(f'drawbox=x=0:y=0:w={int(W * 0.56)}:h={H}:color=black@0.38:t=fill')
        elif a.side == 'right':
            vf.append(f'drawbox=x={int(W * 0.44)}:y=0:w={int(W * 0.56)}:h={H}:color=black@0.38:t=fill')
        else:
            vf.append(f'drawbox=x=0:y=0:w={W}:h={int(H * 0.46)}:color=black@0.38:t=fill')
    fnt = ffx.font(a.font)
    tmp = Path(tempfile.mkdtemp())
    total_h = len(lines) * size * 1.05
    top = 60 if a.side == 'top' else (H - total_h) / 2 - 30
    for i, line in enumerate(lines):
        tf = tmp / f'l{i}.txt'
        tf.write_text(line, encoding='utf-8')
        y = int(top + i * size * 1.05)
        x = {'left': '60', 'right': f'w-tw-60', 'top': '(w-tw)/2'}[a.side]
        color = a.color if i == len(lines) - 1 or len(lines) == 1 else a.color2
        vf.append(f"drawtext=fontfile='{fnt}':textfile='{tf}':fontsize={size}:fontcolor={color}:"
                  f"borderw={max(6, size // 14)}:bordercolor=black:shadowx=6:shadowy=6:shadowcolor=black@0.6:x={x}:y={y}")
    out = Path(a.o)
    q = 2
    while True:
        ffx.run(['-i', a.frame, '-vf', ','.join(vf), '-frames:v', '1', '-q:v', q, out])
        if out.stat().st_size < 2 * 1024 * 1024 or q > 10:
            break
        q += 2
    print(f'{out}  {out.stat().st_size // 1024} KB  words: {" / ".join(lines)}  size {size}px')
    if a.side == 'right' or a.side == 'left':
        print('look at it: words must not cover the face, and nothing important in the bottom-right corner')


def check(a):
    ffx.need()
    ok = True
    for f in a.files:
        i = ffx.probe(f)
        notes = []
        if (i['width'], i['height']) != (W, H):
            notes.append(f'{i["width"]}x{i["height"]} (want 1280x720)')
        if i['size'] >= 2 * 1024 * 1024:
            notes.append(f'{i["size"] / 1048576:.1f} MB (YouTube max 2 MB)')
        if not re.search(r'\.(jpe?g|png|gif|bmp)$', f, re.I):
            notes.append('use JPG or PNG')
        ok &= not notes
        print(('ok   ' if not notes else 'FIX  ') + f'{f}  {i["size"] // 1024} KB' + ('  ' + '; '.join(notes) if notes else ''))
    if a.sheet:
        inputs, parts = [], ''
        for k, f in enumerate(a.files):
            inputs += ['-i', f]
            parts += f'[{k}:v]scale=246:138,pad=262:154:8:8:color=white[t{k}];'
        n = len(a.files)
        ffx.run(inputs + ['-filter_complex', parts + ''.join(f'[t{k}]' for k in range(n)) + f'hstack=inputs={n}' if n > 1
                          else parts + '[t0]null', '-frames:v', '1', a.sheet])
        print(f'phone-size preview -> {a.sheet}  (can you read every word at this size?)')
    sys.exit(0 if ok else 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd')
    f = sub.add_parser('frames'); f.add_argument('video'); f.add_argument('--count', type=int, default=12)
    f.add_argument('--out', default='frames')
    m = sub.add_parser('make'); m.add_argument('frame'); m.add_argument('text'); m.add_argument('-o', required=True)
    m.add_argument('--side', default='left', choices=['left', 'right', 'top']); m.add_argument('--color', default='#FFE600')
    m.add_argument('--color2', default='white'); m.add_argument('--zoom', type=float, default=1.0)
    m.add_argument('--focus', default='0.5,0.4'); m.add_argument('--no-shade', action='store_true')
    m.add_argument('--keep-case', action='store_true'); m.add_argument('--font')
    c = sub.add_parser('check'); c.add_argument('files', nargs='+'); c.add_argument('--sheet')
    a = ap.parse_args()
    {'frames': frames, 'make': make, 'check': check}.get(a.cmd, lambda _: ap.print_help())(a)


if __name__ == '__main__':
    main()
