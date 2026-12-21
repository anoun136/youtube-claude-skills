"""ytlib.py - shared helpers for the yt-* skills. Plain Python 3, no installs.

Paths, time parsing, transcript reading (srt / vtt / YouTube "Show transcript" text),
and the per-video project folder. Imported by the other skills' scripts:

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'yt-setup'))
    import ytlib
"""
import datetime
import json
import os
import re
from pathlib import Path

HOME = Path(os.environ.get('YT_HOME', Path.home() / '.claude' / 'youtube'))
PROJECTS = HOME / 'projects'
NOTES = HOME / 'retention-notes.md'
VOICE = HOME / 'voice.md'
CHANNEL = HOME / 'channel.md'
LEDGER = HOME / 'replied.json'


def ensure_home():
    HOME.mkdir(parents=True, exist_ok=True)
    (HOME / 'stats').mkdir(exist_ok=True)
    PROJECTS.mkdir(exist_ok=True)
    return HOME


# ---------- time ----------

def secs(s):
    """'1:02:03', '4:12', '42', '42.5', '00:00:04,120' -> seconds (float)."""
    s = str(s).strip().replace(',', '.')
    if not s:
        raise ValueError('empty time')
    v = 0.0
    for p in s.split(':'):
        v = v * 60 + float(p)
    return v


def clock(t, ms=False):
    t = max(0.0, float(t))
    whole = int(t) if ms else int(round(t))
    h, m, s = whole // 3600, whole % 3600 // 60, whole % 60
    out = f'{h}:{m:02d}:{s:02d}' if h else f'{m}:{s:02d}'
    if ms:
        out += f'.{int(round((t - int(t)) * 1000)):03d}'
    return out


def iso_duration(d):
    """ISO 8601 'PT1H2M3S' -> seconds."""
    m = re.match(r'P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', d or '')
    if not m:
        return 0
    dd, h, mi, s = (int(x or 0) for x in m.groups())
    return dd * 86400 + h * 3600 + mi * 60 + s


def today():
    return datetime.date.today().isoformat()


# ---------- transcripts ----------

_TS = r'(\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d{1,3})?'


def _plain(text):
    """Transcript copied from YouTube's "Show transcript": a time, then its words (same or next line)."""
    starts, pending = [], None
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            continue
        m = re.match(r'^((?:\d{1,2}:)?\d{1,2}:\d{2})\s*(.*)$', line)
        if m:
            pending = secs(m.group(1))
            if m.group(2):
                starts.append((pending, m.group(2)))
                pending = None
        elif pending is not None:
            starts.append((pending, line))
            pending = None
        elif starts:
            starts[-1] = (starts[-1][0], starts[-1][1] + ' ' + line)
    out = []
    for i, (t, w) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else t + 4
        out.append((t, min(end, t + 10), w))
    return out


def read_transcript(path):
    """-> list of (start, end, text). Handles .srt, .vtt and pasted transcript text."""
    text = Path(path).read_text(encoding='utf-8-sig').replace('\r\n', '\n')
    if '-->' not in text:
        return _plain(text)
    cues, seen = [], set()
    for block in re.split(r'\n\s*\n', text.strip()):
        lines = block.strip().split('\n')
        for i, line in enumerate(lines):
            m = re.match(r'\s*(' + _TS + r')\s*-->\s*(' + _TS + r')', line)
            if m:
                words = ' '.join(l.strip() for l in lines[i + 1:] if l.strip())
                words = re.sub(r'<[^>]+>', '', words)          # vtt word timing tags
                words = re.sub(r'\s+', ' ', words).strip()
                key = (round(secs(m.group(1)), 2), words)
                if words and key not in seen:                   # auto-captions repeat lines
                    seen.add(key)
                    cues.append((secs(m.group(1)), secs(m.group(3)), words))
                break
    # YouTube auto-captions roll: each cue repeats the previous line. Strip the overlap.
    cleaned = []
    for s, e, w in cues:
        if cleaned and w.startswith(cleaned[-1][2]) and len(w) > len(cleaned[-1][2]):
            w = w[len(cleaned[-1][2]):].strip()
        if w:
            cleaned.append((s, e, w))
    return cleaned


def said_between(cues, a, b, lead=4.0):
    """What was said from a little before `a` to `b`: people react to what they just heard."""
    lo = max(0.0, a - lead)
    return ' '.join(w for s, e, w in cues if e > lo and s < b + 0.5)


def write_srt(cues, path):
    def stamp(t):
        t = max(0.0, t)
        ms = int(round(t * 1000))
        return f'{ms // 3600000:02d}:{ms % 3600000 // 60000:02d}:{ms % 60000 // 1000:02d},{ms % 1000:03d}'
    with open(path, 'w', encoding='utf-8') as f:
        for i, (s, e, w) in enumerate(cues, 1):
            f.write(f'{i}\n{stamp(s)} --> {stamp(e)}\n{w}\n\n')


# ---------- projects ----------

def slug(text):
    s = re.sub(r'[^a-z0-9]+', '-', text.lower()).strip('-')
    return s[:48] or 'video'


def project(name, create=True):
    """~/.claude/youtube/projects/<yyyy-mm-dd>-<slug>/ ; matches an existing folder by slug."""
    ensure_home()
    s = slug(name)
    for p in sorted(PROJECTS.glob(f'*{s}*')):
        if p.is_dir():
            return p
    p = PROJECTS / f'{today()}-{s}'
    if create:
        p.mkdir(parents=True, exist_ok=True)
        meta = p / 'project.json'
        if not meta.exists():
            meta.write_text(json.dumps({'name': name, 'created': today(), 'status': 'idea'}, indent=2))
    return p


def load_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(path) + '.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
    tmp.replace(path)
