#!/usr/bin/env python3
"""shorts.py - vertical Shorts with big burned-in captions: cut from a long video, or built from a script.

FROM A LONG VIDEO
  python3 shorts.py lines talk.srt                       transcript with times, one cue a line
  python3 shorts.py candidates talk.srt [--curve curve.txt] [--top 10]
      20-58 s windows that start and end on sentence edges, ranked by rewatch spikes (from
      ytapi.py retention), strong openers, numbers and questions. A shortlist for you to judge.
  python3 shorts.py cut long.mp4 --start 4:12 --end 4:58 -o short-1.mp4 [--srt talk.srt]
      [--mode crop|blur|fit] [--x 0.5] [--hook "TEXT FOR 0-3s"] [--words 3] [--no-captions]
      crop: fill 9:16 by cropping around --x (0 left .. 1 right): talking heads.
      blur: whole frame centred on a blurred copy of itself: screen recordings, wide shots, games.
      fit:  whole frame on black.

FROM NOTHING BUT A SCRIPT (faceless / B-roll Shorts)
  python3 shorts.py create --script lines.txt --media media/ -o short.mp4
      [--voice my-voice.m4a [--voice-srt my-voice.srt]] [--say [--say-voice Samantha]]
      [--music bed.mp3] [--hook "TEXT"] [--words 3]
      lines.txt: one spoken line per line. media/: images and/or clips, used in name order, one per
      line (cycled if fewer). Images get a slow push-in. --voice uses your own recording (timed per
      line by length, or exactly with --voice-srt). --say makes a SCRATCH voice with macOS `say` for
      timing and review only. Music is ducked under the voice.

CHECK
  python3 shorts.py check short-*.mp4                    1080x1920, 9:16, <= 3 min, audio, fps
  python3 shorts.py frame short-1.mp4 --at 0:02 -o f.jpg one frame, to look at the crop

Audio is normalised to -14 LUFS. Needs ffmpeg with libass. Sends nothing anywhere.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'yt-setup'))
import ffx  # noqa: E402
import ytlib  # noqa: E402

VW, VH, FPS = 1080, 1920, 30
# zoompan moves: (zoom, x, y) expressions; {f} = frames in the shot
MOVES = [
    ('1.0+0.22*on/{f}', 'iw/2-(iw/zoom/2)', 'ih/2-(ih/zoom/2)'),                 # punch in, centre
    ('1.3', '(iw-iw/zoom)*on/{f}', 'ih/2-(ih/zoom/2)'),                          # pan left -> right
    ('1.28-0.2*on/{f}', 'iw/2-(iw/zoom/2)', 'ih*0.3-(ih/zoom/2)'),               # pull out, upper third
    ('1.3', '(iw-iw/zoom)*(1-on/{f})', 'ih/2-(ih/zoom/2)'),                      # pan right -> left
    ('1.12+0.25*on/{f}', 'iw*0.55-(iw/zoom/2)', 'ih*0.42-(ih/zoom/2)'),          # fast punch, off-centre
]
OPENERS = r"^(here'?s|the (secret|trick|problem|mistake|reason)|nobody|never|stop|this is|if you|most people|i (was|thought|tried|made|lost|found))\b"
WEAK_START = r'^(so|and|but|um|uh|like|yeah|okay|ok|anyway|also)\b'


# ------------------------------------------------------------------ captions

def chunk_cues(cues, n_words):
    """Split cues into n-word pieces with time shared by character length (reads like word-by-word)."""
    out = []
    for s, e, text in cues:
        words = text.split()
        if not words:
            continue
        groups = [words[i:i + n_words] for i in range(0, len(words), n_words)]
        total = sum(len(' '.join(g)) for g in groups) or 1
        t = s
        for g in groups:
            d = (e - s) * len(' '.join(g)) / total
            out.append((t, t + d, ' '.join(g)))
            t += d
    return out


def ass_time(t):
    t = max(0.0, t)
    cs = int(round(t * 100))
    return f'{cs // 360000}:{cs % 360000 // 6000:02d}:{cs % 6000 // 100:02d}.{cs % 100:02d}'


def ass_escape(s):
    return s.replace('\\', '\\\\').replace('{', '(').replace('}', ')').replace('\n', ' ')


def write_ass(path, chunks, font_name, hook=None, hook_secs=3.0, upper=True):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {VW}
PlayResY: {VH}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font_name},108,&H00FFFFFF,&H0000E6FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,9,4,2,70,70,640,1
Style: Hook,{font_name},124,&H0000E6FF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,10,5,8,60,60,240,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    if hook:
        lines.append(f'Dialogue: 1,{ass_time(0)},{ass_time(hook_secs)},Hook,,0,0,0,,{ass_escape(hook.upper())}')
    for i, (s, e, w) in enumerate(chunks):
        nxt = chunks[i + 1][0] if i + 1 < len(chunks) else e
        e = min(max(e, s + 0.25), nxt if nxt > s else e)            # no overlaps, no flicker
        txt = ass_escape(w.upper() if upper else w)
        ws = txt.split(' ')
        tot = sum(len(x) for x in ws) or 1
        t0 = s
        for j, w in enumerate(ws):                                        # current word in yellow, popped
            t1 = e if j == len(ws) - 1 else t0 + (e - s) * len(w) / tot
            parts = [(r'{\c&H00E6FF&\fscx112\fscy112}' + x + r'{\c&HFFFFFF&\fscx100\fscy100}') if k == j else x
                     for k, x in enumerate(ws)]
            pop = r'{\fscx88\fscy88\t(0,80,\fscx100\fscy100)}' if j == 0 else ''
            lines.append(f'Dialogue: 0,{ass_time(t0)},{ass_time(t1)},Cap,,0,0,0,,{pop}' + ' '.join(parts))
            t0 = t1
    Path(path).write_text(head + '\n'.join(lines) + '\n', encoding='utf-8')


# ------------------------------------------------------------------ framing

def frame_filter(mode, x, src_w, src_h):
    if mode == 'crop':
        return (f'scale=-2:{VH}:flags=lanczos,crop={VW}:{VH}:(iw-{VW})*{x}:0,setsar=1')
    if mode == 'blur':
        return (f'split[a][b];[a]scale={VW}:{VH}:force_original_aspect_ratio=increase,crop={VW}:{VH},'
                f'boxblur=30:5,eq=brightness=-0.08[bg];[b]scale={VW}:-2:flags=lanczos[fg];'
                f'[bg][fg]overlay=(W-w)/2:(H-h)/2-140,setsar=1')
    return f'scale={VW}:-2:flags=lanczos,pad={VW}:{VH}:(ow-iw)/2:(oh-ih)/2-140:black,setsar=1'


def encode_args(out):
    return ['-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', str(FPS),
            '-c:a', 'aac', '-b:a', '160k', '-ar', '48000', '-movflags', '+faststart', str(out)]


# ------------------------------------------------------------------ commands

def lines_cmd(a):
    for s, e, w in ytlib.read_transcript(a.srt):
        print(f'{ytlib.clock(s):>7}-{ytlib.clock(e):<7} {w}')


def candidates_cmd(a):
    cues = ytlib.read_transcript(a.srt)
    spikes = []
    if a.curve:
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'yt-retention'))
        import retention
        an = retention.analyse(retention.read_curve(a.curve), cues)
        spikes = [(s['a'], s['b'], s['gain']) for s in an['spikes']]
        weak = [(d['a'], d['b']) for d in an['drops']]
    else:
        weak = []
    starts = [i for i, c in enumerate(cues) if not re.match(WEAK_START, c[2].lower())
              and (i == 0 or re.search(r'[.!?]["\']?$', cues[i - 1][2]) or cues[i][0] - cues[i - 1][1] > 0.6)]
    wins = []
    for i in starts:
        for j in range(i, len(cues)):
            dur = cues[j][1] - cues[i][0]
            if dur > 58:
                break
            if dur < 20 or not re.search(r'[.!?]["\']?$', cues[j][2]):
                continue
            text = ' '.join(c[2] for c in cues[i:j + 1])
            s, e = cues[i][0], cues[j][1]
            sc = 1.0
            sc += sum(g for a0, b0, g in spikes if a0 < e and b0 > s) * 0.6
            sc -= sum(1 for a0, b0 in weak if a0 < e and b0 > s) * 0.8
            first = cues[i][2].lower()
            if re.match(OPENERS, first): sc += 1.2
            if '?' in first: sc += 0.6
            if re.search(r'\d', text): sc += 0.4
            if re.search(r"\b(mistake|secret|never|always|wrong|actually|surprising|worst|best)\b", text.lower()): sc += 0.5
            sc += 0.3 if 25 <= dur <= 45 else 0
            wins.append((sc, s, e, text))
    wins.sort(reverse=True)
    chosen = []
    for w in wins:
        if all(w[2] <= c[1] or w[1] >= c[2] for c in chosen):
            chosen.append(w)
        if len(chosen) == a.top:
            break
    for k, (sc, s, e, text) in enumerate(chosen, 1):
        print(f'{k}. {ytlib.clock(s)}-{ytlib.clock(e)} ({e - s:.0f}s) score {sc:.1f}\n   "{text[:260]}"\n')
    if not chosen:
        print('no clean 20-58 s windows: the transcript may lack punctuation; pick by hand from `lines`.')


def cut_cmd(a):
    ffx.need()
    s, e = ytlib.secs(a.start), ytlib.secs(a.end)
    if e <= s:
        sys.exit('end must be after start')
    if e - s > 180:
        sys.exit('Shorts can be 3 minutes at most')
    info = ffx.probe(a.video)
    tmp = Path(tempfile.mkdtemp())
    vf = frame_filter(a.mode, a.x, info['width'], info['height'])
    if not a.no_captions and a.srt:
        cues = [(max(cs, s) - s, min(ce, e) - s, w) for cs, ce, w in ytlib.read_transcript(a.srt) if ce > s and cs < e]
        fnt = ffx.font(a.font)
        write_ass(tmp / 'subs.ass', chunk_cues(cues, a.words), ffx.font_family(fnt), a.hook, a.hook_secs)
        shutil.copy(fnt, tmp / Path(fnt).name)
        vf += f",subtitles=subs.ass:fontsdir=."
    elif a.hook:
        write_ass(tmp / 'subs.ass', [], ffx.font_family(ffx.font(a.font)), a.hook, a.hook_secs)
        shutil.copy(ffx.font(a.font), tmp / Path(ffx.font(a.font)).name)
        vf += ",subtitles=subs.ass:fontsdir=."
    out = Path(a.o).resolve()
    args = ['-ss', f'{s:.3f}', '-to', f'{e:.3f}', '-i', str(Path(a.video).resolve())]
    if a.mode == 'blur':
        args += ['-filter_complex', f'[0:v]{vf}[v]', '-map', '[v]', '-map', '0:a?']
    else:
        args += ['-vf', vf]
    args += ['-af', 'loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,alimiter=limit=0.84:attack=3:release=60:level=disabled,afade=t=in:d=0.05'] + encode_args(out)
    ffx.run(args, cwd=tmp)
    print(f'{out}  {e - s:.1f}s  mode={a.mode}' + (f' x={a.x}' if a.mode == 'crop' else ''))


def _say(text, voice, path):
    cmd = ['say', '-o', str(path), '--data-format=LEI16@48000']
    if voice:
        cmd += ['-v', voice]
    subprocess.run(cmd + [text], check=True)


def create_cmd(a):
    ffx.need()
    lines = [l.strip() for l in Path(a.script).read_text(encoding='utf-8').splitlines() if l.strip() and not l.startswith('#')]
    if not lines:
        sys.exit('script has no lines')
    media = sorted(p for p in Path(a.media).iterdir()
                   if p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp', '.mp4', '.mov', '.m4v', '.mkv', '.webm'))
    if not media:
        sys.exit(f'no images or clips in {a.media}')
    tmp = Path(tempfile.mkdtemp())
    # 1. voice + timing per line
    if a.say:
        if not shutil.which('say'):
            sys.exit('--say needs macOS. Record your own voice and pass --voice instead.')
        parts, t, timing = [], 0.0, []
        for i, l in enumerate(lines):
            p = tmp / f'v{i}.wav'
            _say(l, a.say_voice, p)
            d = ffx.probe(p)['duration'] + a.gap
            timing.append((t, t + d - a.gap, l)); t += d
            parts.append(p)
        lst = tmp / 'voice.txt'
        sil = tmp / 'gap.wav'
        ffx.run(['-f', 'lavfi', '-i', f'anullsrc=r=48000:cl=mono', '-t', str(a.gap), sil])
        lst.write_text(''.join(f"file '{p}'\nfile '{sil}'\n" for p in parts))
        voice = tmp / 'voice.wav'
        ffx.run(['-f', 'concat', '-safe', '0', '-i', lst, '-c:a', 'pcm_s16le', voice])
        print('scratch voice made with macOS say: for timing and review only, re-record in your own voice before posting')
    elif a.voice:
        voice = Path(a.voice).resolve()
        total = ffx.probe(voice)['duration']
        if a.voice_srt:
            timing = ytlib.read_transcript(a.voice_srt)          # phrase cues -> captions
            lsrt = Path(a.voice_srt).with_suffix('.lines.srt')
            if lsrt.exists():
                vtiming = ytlib.read_transcript(lsrt)              # line cues -> one visual per script line
        else:
            chars = sum(len(l) for l in lines)
            t, timing = 0.0, []
            for l in lines:
                d = total * len(l) / chars
                timing.append((t, t + d, l)); t += d
            print('captions timed by line length: pass --voice-srt for exact timing')
    else:
        sys.exit('give --voice your-recording.m4a, or --say for a scratch voice')
    total = max(timing[-1][1], ffx.probe(voice)['duration'] if a.voice else 0) + 0.6
    vt = locals().get('vtiming') or timing
    if total > 180:
        sys.exit(f'{total:.0f}s: Shorts can be 3 minutes at most. Cut lines.')
    # 2. one visual segment per line
    segs = []
    for i, (s, e, _) in enumerate(vt):
        nxt = vt[i + 1][0] if i + 1 < len(vt) else total
        d = max(0.5, nxt - s if i + 1 < len(vt) else total - s)
        if i == 0:
            d += s                                              # first shot covers from 0
        m = media[i % len(media)]
        out = tmp / f's{i:03d}.mp4'
        info = ffx.probe(m)
        still = m.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp')
        if still:
            n = max(1, round(d / a.cut_every))
            parts = []
            for k in range(n):
                dd = d / n
                frames = int(dd * FPS) + 1
                st = MOVES[(i * 3 + k) % len(MOVES)]
                z, x, y = (v.format(f=frames) for v in st)
                flash = ',fade=t=in:st=0:d=0.12:color=white' if k == 0 and i > 0 else ''
                vf = (f'scale={VW * 2}:{VH * 2}:force_original_aspect_ratio=increase,crop={VW * 2}:{VH * 2},'
                      f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={VW}x{VH}:fps={FPS},"
                      f'eq=contrast=1.08:saturation=1.2,vignette=PI/5,setsar=1{flash}')
                po = tmp / f's{i:03d}_{k}.mp4'
                ffx.run(['-loop', '1', '-i', m, '-t', f'{dd:.3f}', '-vf', vf, '-an', '-c:v', 'libx264', '-preset',
                         'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(FPS), po])
                parts.append(po)
            (tmp / f'p{i}.txt').write_text(''.join(f"file '{q}'\n" for q in parts))
            ffx.run(['-f', 'concat', '-safe', '0', '-i', tmp / f'p{i}.txt', '-c', 'copy', out])
        else:
            mode = 'crop' if info['height'] >= info['width'] * 0.9 else a.clip_mode
            vf = frame_filter(mode, 0.5, info['width'], info['height'])
            loop = ['-stream_loop', '-1'] if info['duration'] < d else []
            fargs = ['-filter_complex', f'[0:v]{vf}[v]', '-map', '[v]'] if mode == 'blur' else ['-vf', vf]
            ffx.run(loop + ['-i', m, '-t', f'{d:.3f}'] + fargs + ['-an', '-c:v', 'libx264', '-preset', 'veryfast',
                                                              '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(FPS), out])
        segs.append(out)
    (tmp / 'segs.txt').write_text(''.join(f"file '{p}'\n" for p in segs))
    ffx.run(['-f', 'concat', '-safe', '0', '-i', tmp / 'segs.txt', '-c', 'copy', tmp / 'visual.mp4'])
    # 3. captions, voice, music
    fnt = ffx.font(a.font)
    shutil.copy(fnt, tmp / Path(fnt).name)
    write_ass(tmp / 'subs.ass', chunk_cues(timing, a.words), ffx.font_family(fnt), a.hook, a.hook_secs)
    out = Path(a.o).resolve()
    # audio is made as its own file first, so nothing in the video graph can drift or cut it short.
    # Static gain to -14 LUFS (no dynamic loudnorm pumping), then a gentle peak limiter.
    ffx.run(['-i', str(voice), '-af', f'aresample=48000,apad=whole_dur={total:.3f}', '-ac', '1', tmp / 'v.wav'])
    meas = subprocess.run([ffx.FFMPEG, '-hide_banner', '-i', str(tmp / 'v.wav'), '-af', 'ebur128=framelog=quiet',
                           '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = re.findall(r'I:\s+(-?[0-9.]+) LUFS', meas)
    gain = max(-20.0, min(20.0, -15.5 - float(m[-1]))) if m else 0.0
    vchain = f'acompressor=threshold=-20dB:ratio=2.5:attack=8:release=150:makeup=1,volume={gain + 1.5:.2f}dB'
    if a.music:
        ffx.run(['-stream_loop', '-1', '-i', str(Path(a.music).resolve()), '-i', tmp / 'v.wav', '-filter_complex',
                 f'[1:a]{vchain},asplit[v1][v2];[0:a]aresample=48000,volume=0.25[m];'
                 '[m][v1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[duck];'
                 '[v2][duck]amix=inputs=2:duration=first:normalize=0,'
                 'alimiter=limit=0.75:attack=6:release=120:level=disabled[a]', '-map', '[a]',
                 '-t', f'{total:.3f}', '-ar', '48000', tmp / 'mix.wav'])
    else:
        ffx.run(['-i', tmp / 'v.wav', '-af', f'{vchain},alimiter=limit=0.75:attack=6:release=120:level=disabled',
                 '-t', f'{total:.3f}', '-ar', '48000', tmp / 'mix.wav'])
    bar = (f'color=c=0xFFE14D:s={VW}x14:r={FPS}[bar];'
           f"[vs][bar]overlay=x='-W+W*t/{total:.3f}':y=0:shortest=1[v]")
    args = ['-i', 'visual.mp4', '-i', 'mix.wav', '-filter_complex', f'[0:v]subtitles=subs.ass:fontsdir=.[vs];{bar}',
            '-map', '[v]', '-map', '1:a', '-t', f'{total:.3f}'] + encode_args(out)
    ffx.run(args, cwd=tmp)
    srt = out.with_suffix('.srt')
    ytlib.write_srt(timing, srt)
    print(f'{out}  {total:.1f}s, {len(lines)} lines, {len(media)} media files; captions also saved as {srt.name}')


def check_cmd(a):
    ffx.need()
    ok = True
    for f in a.files:
        i = ffx.probe(f)
        notes = []
        if i['height'] <= i['width']:
            notes.append(f'{i["width"]}x{i["height"]} is not vertical')
        elif abs(i['width'] / i['height'] - 9 / 16) > 0.02:
            notes.append(f'{i["width"]}x{i["height"]} is not 9:16')
        if i['height'] < 1280:
            notes.append('under 720p wide; 1080x1920 looks sharper')
        if i['duration'] > 180:
            notes.append(f'{i["duration"]:.0f}s: over the 3-minute Shorts limit')
        elif i['duration'] > 60:
            notes.append(f'{i["duration"]:.0f}s: allowed, but under 60 s usually holds viewers better')
        if i['duration'] < 10:
            notes.append(f'{i["duration"]:.0f}s: very short; it should still say one complete thing')
        if not i['audio']:
            notes.append('no audio track')
        if i['fps'] and i['fps'] < 24:
            notes.append(f'{i["fps"]:.0f} fps')
        ok &= not [n for n in notes if 'allowed' not in n and 'very short' not in n]
        print(('ok   ' if not notes else 'note ') + f'{f}  {i["width"]}x{i["height"]} {i["duration"]:.1f}s '
              f'{i["size"] / 1048576:.1f} MB' + ('  ' + '; '.join(notes) if notes else ''))
    sys.exit(0 if ok else 1)


def frame_cmd(a):
    ffx.need()
    ffx.run(['-ss', f'{ytlib.secs(a.at):.2f}', '-i', a.video, '-frames:v', '1', '-q:v', '3', '-vf', 'scale=540:-2', a.o])
    print(a.o)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd')
    p = sub.add_parser('lines'); p.add_argument('srt')
    p = sub.add_parser('candidates'); p.add_argument('srt'); p.add_argument('--curve'); p.add_argument('--top', type=int, default=10)
    for name in ('cut', 'create'):
        p = sub.add_parser(name)
        p.add_argument('-o', required=True); p.add_argument('--hook'); p.add_argument('--hook-secs', type=float, default=3.0)
        p.add_argument('--words', type=int, default=3); p.add_argument('--font')
        if name == 'cut':
            p.add_argument('video'); p.add_argument('--start', required=True); p.add_argument('--end', required=True)
            p.add_argument('--srt'); p.add_argument('--mode', default='crop', choices=['crop', 'blur', 'fit'])
            p.add_argument('--x', type=float, default=0.5); p.add_argument('--no-captions', action='store_true')
        else:
            p.add_argument('--script', required=True); p.add_argument('--media', required=True)
            p.add_argument('--voice'); p.add_argument('--voice-srt'); p.add_argument('--say', action='store_true')
            p.add_argument('--say-voice'); p.add_argument('--music'); p.add_argument('--gap', type=float, default=0.15)
            p.add_argument('--clip-mode', default='blur', choices=['crop', 'blur', 'fit'])
            p.add_argument('--cut-every', type=float, default=1.7, help='seconds per shot for still images')
    p = sub.add_parser('check'); p.add_argument('files', nargs='+')
    p = sub.add_parser('frame'); p.add_argument('video'); p.add_argument('--at', default='0:01'); p.add_argument('-o', default='frame.jpg')
    a = ap.parse_args()
    {'lines': lines_cmd, 'candidates': candidates_cmd, 'cut': cut_cmd, 'create': create_cmd,
     'check': check_cmd, 'frame': frame_cmd}.get(a.cmd, lambda _: ap.print_help())(a)


if __name__ == '__main__':
    main()
