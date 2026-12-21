"""ffx.py - small ffmpeg helpers shared by yt-thumb and yt-shorts. Needs ffmpeg + ffprobe on PATH."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

FONT_CANDIDATES = [
    '/System/Library/Fonts/Supplemental/Arial Black.ttf',
    '/System/Library/Fonts/Supplemental/Impact.ttf',
    '/Library/Fonts/Arial Black.ttf',
    '/System/Library/Fonts/Supplemental/Arial Bold.ttf',
    '/usr/share/fonts/truetype/msttcorefonts/Arial_Black.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    'C:/Windows/Fonts/ariblk.ttf', 'C:/Windows/Fonts/impact.ttf',
]


def _find(tool):
    """Prefer a full build (libass + freetype): $YT_FFMPEG_DIR, Homebrew's keg-only ffmpeg-full, then PATH."""
    dirs = [os.environ.get('YT_FFMPEG_DIR', ''), '/opt/homebrew/opt/ffmpeg-full/bin', '/usr/local/opt/ffmpeg-full/bin']
    for d in dirs:
        if d and Path(d, tool).exists():
            return str(Path(d, tool))
    return shutil.which(tool)


FFMPEG, FFPROBE = _find('ffmpeg'), _find('ffprobe')


def need():
    if not FFMPEG or not FFPROBE:
        sys.exit('ffmpeg is not installed. Mac: brew install ffmpeg-full   Windows: winget install ffmpeg   Linux: apt install ffmpeg')


def font(path=None):
    if path:
        return path
    env = os.environ.get('YT_FONT')
    if env and Path(env).exists():
        return env
    for f in FONT_CANDIDATES:
        if Path(f).exists():
            return f
    sys.exit('no bold font found: pass --font /path/to/font.ttf or set YT_FONT')


def font_family(path):
    """Family name libass should look for (best effort from the file name)."""
    name = Path(path).stem.replace('_', ' ')
    return {'Arial Black': 'Arial Black', 'Impact': 'Impact', 'ariblk': 'Arial Black', 'impact': 'Impact',
            'DejaVuSans-Bold': 'DejaVu Sans'}.get(name, re.sub(r'[- ]?(Bold|Regular)$', '', name))


def run(args, cwd=None, quiet=True):
    cmd = [FFMPEG, '-hide_banner', '-y', '-loglevel', 'error'] + [str(a) for a in args]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    if p.returncode != 0:
        sys.exit('ffmpeg failed:\n' + ' '.join(cmd) + '\n' + p.stderr[-1500:])
    return p


def probe(path):
    p = subprocess.run([FFPROBE, '-v', 'error', '-print_format', 'json', '-show_format', '-show_streams', str(path)],
                       capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(f'cannot read {path}: {p.stderr[-300:]}')
    d = json.loads(p.stdout)
    v = next((s for s in d['streams'] if s['codec_type'] == 'video'), {})
    a = next((s for s in d['streams'] if s['codec_type'] == 'audio'), None)
    fr = v.get('avg_frame_rate', '0/1').split('/')
    rot = 0
    for sd in v.get('side_data_list', []) or []:
        rot = int(sd.get('rotation', 0) or 0)
    w, h = v.get('width', 0), v.get('height', 0)
    if abs(rot) in (90, 270):
        w, h = h, w
    return {'duration': float(d['format'].get('duration', 0) or 0), 'width': w, 'height': h,
            'fps': float(fr[0]) / float(fr[1]) if len(fr) == 2 and float(fr[1]) else 0,
            'audio': a is not None, 'size': int(d['format'].get('size', 0) or 0),
            'vcodec': v.get('codec_name'), 'is_image': d['format'].get('format_name', '').endswith('_pipe') or
            d['format'].get('format_name') in ('image2', 'png_pipe', 'jpeg_pipe', 'webp_pipe')}


def frame_stat(video, t, vf):
    """Run a filter on one frame and return signalstats YAVG of the result."""
    p = subprocess.run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-ss', f'{t:.2f}', '-i', str(video),
                        '-frames:v', '1', '-vf', vf + ',signalstats,metadata=print:file=-', '-f', 'null', '-'],
                       capture_output=True, text=True)
    m = re.search(r'YAVG=([\d.]+)', p.stdout + p.stderr)
    return float(m.group(1)) if m else None
