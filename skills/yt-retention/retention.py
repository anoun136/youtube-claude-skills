#!/usr/bin/env python3
"""retention.py - find the exact seconds people stop watching (and rewatch), and what was said right then.

  python3 retention.py drops curve.txt [--srt captions.srt] [--top 5] [--json out.json]
      curve.txt: one point a line, "0:42 61%" (ytapi.py retention writes it, with a third column:
      how this moment compares with similar-length videos, 0-100, 50 = typical). Prints:
        - the first-30-seconds loss (the hook's grade)
        - the steepest drops after that, with what was said and a likely cause
        - rewatch spikes (the best moments: Shorts candidates)
        - stretches that are weak against similar videos
        - the "end-screen cliff" (people leaving once they sense the end)

  python3 retention.py note "Video title" 0:42 CAUSE "what happened" "the fix"
      Adds a finding to ~/.claude/youtube/retention-notes.md. CAUSE is one of:
      slow-intro, tangent, late-payoff, repeat, sponsor, ending-signal, confusing, dead-air,
      broken-promise, pacing, other. yt-script and yt-hook read these notes.

  python3 retention.py patterns
      Which causes repeat across your videos: the habits to fix first.

Plain Python 3, no installs. Sends nothing anywhere.
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'yt-setup'))
import ytlib  # noqa: E402

INTRO = 30
CAUSES = ['slow-intro', 'tangent', 'late-payoff', 'repeat', 'sponsor', 'ending-signal', 'confusing',
          'dead-air', 'broken-promise', 'pacing', 'other']
CLUES = [
    ('sponsor', r'\b(sponsor|brought to you|promo code|discount code|link in the description|use code|partnered)\b'),
    ('ending-signal', r"\b(that'?s (pretty much |about )?(it|all)|to wrap up|in conclusion|wrapping up|thanks for watching|see you next|before you go|final thoughts)\b"),
    ('slow-intro', r"\b(before we (get|start|begin|dive)|welcome back|my name is|in today'?s video|quick story|let me introduce|if you'?re new)\b"),
    ('repeat', r'\b(as i (said|mentioned)|again,|like i said|once again|to recap)\b'),
    ('tangent', r'\b(by the way|side note|random(ly)?|funny story|off topic|anyway)\b'),
    ('broken-promise', r'\b(subscribe|hit the bell|like button|smash)\b'),
]


def read_curve(path):
    pts = []
    for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
        if line.lstrip().startswith('#'):
            continue
        m = re.match(r'\s*([\d:.]+)\s*[,;\t ]\s*([\d.]+)\s*%?(?:\s*[,;\t ]\s*([\d.]+))?', line)
        if m:
            pts.append((ytlib.secs(m.group(1)), float(m.group(2)), float(m.group(3)) if m.group(3) else None))
    pts.sort()
    out = []
    for p in pts:
        if not out or p[0] > out[-1][0]:
            out.append(p)
    if len(out) < 3:
        sys.exit('need at least three points on the curve')
    return out


def guess_cause(text, t, end):
    low = text.lower()
    for cause, rx in CLUES:
        if re.search(rx, low):
            return cause
    if not text.strip():
        return 'dead-air'
    if t > end * 0.85:
        return 'ending-signal'
    return ''


def analyse(curve, cues):
    end = curve[-1][0]
    steps = []
    for (t0, p0, r0), (t1, p1, r1) in zip(curve, curve[1:]):
        dt = max(t1 - t0, 0.001)
        steps.append({'a': t0, 'b': t1, 'from': p0, 'to': p1, 'rate': (p0 - p1) / dt * 10, 'rel': r1})
    body = sorted(s['rate'] for s in steps if s['a'] >= INTRO and s['rate'] > 0) or [0.0]
    typical = body[len(body) // 2]
    steep = max(2.5 * typical, 0.8)

    def runs(pred):
        out, cur = [], None
        for s in steps:
            if pred(s):
                if cur and abs(cur['b'] - s['a']) < 1e-6:
                    cur.update(b=s['b'], to=s['to'])
                else:
                    cur = dict(s); out.append(cur)
            else:
                cur = None
        return out

    drops = runs(lambda s: s['a'] >= INTRO and s['rate'] >= steep)
    for d in drops:
        # falling straight back after a rewatch spike is not people leaving: discount the rise
        rose, j = 0.0, steps.index(next(s for s in steps if s['a'] == d['a'])) - 1
        while j >= 0 and steps[j]['to'] > steps[j]['from']:
            rose += steps[j]['to'] - steps[j]['from']; j -= 1
        d['lost'] = d['from'] - d['to'] - rose
        d['x'] = (d['rate'] / typical) if typical > 0 else 0
        d['said'] = ytlib.said_between(cues, d['a'], d['b']) if cues else ''
        d['cause'] = guess_cause(d['said'], d['a'], end) if cues else ''
    drops = [d for d in drops if d['lost'] >= 0.8]
    drops.sort(key=lambda d: d['lost'] * max(d['x'], 1), reverse=True)

    spikes = runs(lambda s: s['to'] > s['from'])
    for s in spikes:
        s['gain'] = s['to'] - s['from']
        s['said'] = ytlib.said_between(cues, s['a'], s['b'], lead=1) if cues else ''
    spikes = sorted((s for s in spikes if s['gain'] >= 0.8), key=lambda s: s['gain'], reverse=True)

    weak = []
    if any(p[2] is not None for p in curve):
        cur = None
        for t, p, r in curve:
            if r is not None and r < 35 and t >= INTRO:
                if cur:
                    cur['b'] = t; cur['min'] = min(cur['min'], r)
                else:
                    cur = {'a': t, 'b': t, 'min': r}; weak.append(cur)
            else:
                cur = None
        weak = [w for w in weak if w['b'] - w['a'] >= 0.04 * end]
        for w in weak:
            w['said'] = ytlib.said_between(cues, w['a'], min(w['b'], w['a'] + 20)) if cues else ''

    intro_pts = [p for t, p, _ in curve if t <= INTRO]
    intro_loss = curve[0][1] - min(intro_pts) if intro_pts else 0
    at30 = min(intro_pts) if intro_pts else curve[0][1]
    tail = [s for s in steps if s['a'] >= end * 0.9]
    tail_rate = sum(s['rate'] for s in tail) / len(tail) if tail else 0
    return {'end': end, 'points': len(curve), 'final': curve[-1][1], 'at30': at30, 'intro_loss': intro_loss,
            'typical': typical, 'drops': drops, 'spikes': spikes, 'weak': weak,
            'end_cliff': tail_rate > 2.5 * typical and tail_rate > 1}


def hook_grade(at30, short):
    if short:
        return 'Short: judge by how far it stays near 100% and whether it loops above 100%.'
    if at30 >= 70: return 'strong hook (70%+ still there at 0:30)'
    if at30 >= 55: return 'average hook (55-70% at 0:30)'
    return 'weak hook: under 55% still watching at 0:30. The opening is the first fix.'


def drops_cmd(args):
    curve = read_curve(args.curve)
    cues = ytlib.read_transcript(args.srt) if args.srt else []
    a = analyse(curve, cues)
    C = ytlib.clock
    short = a['end'] <= 180
    print(f'{a["points"]} points over {C(a["end"])}; {a["final"]:.0f}% still watching at the end.')
    print(f'\nFirst {INTRO}s: {a["intro_loss"]:.0f} points lost, {a["at30"]:.0f}% left at 0:30 - {hook_grade(a["at30"], short)}')
    if cues:
        print(f'   opening words: "{ytlib.said_between(cues, 0, 15, lead=0)[:300]}"')
    print('\nSteepest drops after the opening:' if a['drops'] else '\nNo sharp drops after the opening: a smooth slide.')
    for i, d in enumerate(a['drops'][:args.top], 1):
        print(f'\n{i}. {C(d["a"])}-{C(d["b"])}: {d["from"]:.0f}% -> {d["to"]:.0f}% (-{d["lost"]:.1f} pts'
              + (f', {d["x"]:.1f}x the usual slide' if d['x'] >= 1.5 else '') + ')'
              + (f'  likely: {d["cause"]}' if d['cause'] else ''))
        if cues:
            print(f'   said: "{d["said"][:400] or "(nothing said here: dead air or music?)"}"')
    if a['spikes']:
        print('\nRewatched (people went back to see it again - your best moments, Shorts candidates):')
        for s in a['spikes'][:args.top]:
            print(f'   {C(s["a"])}-{C(s["b"])}: +{s["gain"]:.1f} pts' + (f'  "{s["said"][:200]}"' if cues else ''))
    if a['weak']:
        print('\nWeak against similar-length videos (below 35/100):')
        for w in a['weak'][:args.top]:
            print(f'   {C(w["a"])}-{C(w["b"])} (lowest {w["min"]:.0f})' + (f'  "{w["said"][:200]}"' if cues else ''))
    if a['end_cliff']:
        print('\nEnd cliff: people leave fast in the last 10% - they sensed the end. Move the outro later, '
              'tease what comes next, or end on the payoff and stop.')
    if args.json:
        Path(args.json).write_text(json.dumps(a, indent=2))
        print(f'\n-> {args.json}')


def note_cmd(args):
    if args.cause not in CAUSES:
        sys.exit(f'cause must be one of: {", ".join(CAUSES)}')
    ytlib.ensure_home()
    new = not ytlib.NOTES.exists()
    with ytlib.NOTES.open('a', encoding='utf-8') as f:
        if new:
            f.write('# Retention notes\n\nWhere viewers left, why, and the fix. yt-script and yt-hook read this before writing.\n'
                    'Format: date | video | second | cause | what happened | fix\n\n')
        f.write(f'- {ytlib.today()} | {args.title} | {args.at} | {args.cause} | {args.what.rstrip(".")} | {args.fix.rstrip(".")}\n')
    print(f'added to {ytlib.NOTES}')


def patterns_cmd(_args):
    if not ytlib.NOTES.exists():
        sys.exit('no retention notes yet: run /yt-retention first')
    rows = [l[2:].split(' | ') for l in ytlib.NOTES.read_text().splitlines() if l.startswith('- ') and ' | ' in l]
    c = Counter(r[3] for r in rows if len(r) >= 6)
    vids = {r[1] for r in rows}
    print(f'{len(rows)} findings across {len(vids)} videos.\n')
    for cause, n in c.most_common():
        fixes = [r[5] for r in rows if len(r) >= 6 and r[3] == cause][-2:]
        print(f'{n:3}x {cause:15} latest fixes: {" / ".join(fixes)}')
    if c:
        print(f'\nHabit to fix first: {c.most_common(1)[0][0]}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd')
    d = sub.add_parser('drops'); d.add_argument('curve'); d.add_argument('--srt'); d.add_argument('--top', type=int, default=5)
    d.add_argument('--json')
    n = sub.add_parser('note'); n.add_argument('title'); n.add_argument('at'); n.add_argument('cause')
    n.add_argument('what'); n.add_argument('fix')
    sub.add_parser('patterns')
    args = ap.parse_args()
    {'drops': drops_cmd, 'note': note_cmd, 'patterns': patterns_cmd}.get(args.cmd, lambda a: ap.print_help())(args)


if __name__ == '__main__':
    main()
