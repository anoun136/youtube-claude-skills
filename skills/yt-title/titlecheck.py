#!/usr/bin/env python3
"""titlecheck.py - title formulas, and a check that shows each title the way YouTube really shows it.

  python3 titlecheck.py formulas [--lever curiosity]   the formulas (id, pattern, example, when to use)
  python3 titlecheck.py check titles.txt [--keyword "main phrase"] [--past past.json]
      one title a line (or "-" for stdin, or the title itself in quotes)

For each title it renders an estimate of what is visible in three places, using Roboto glyph widths:
  phone home feed   2 lines, ~343 px wide at 16 px
  phone search/sugg 2 lines, ~190 px wide at 14 px (title beside a small thumbnail)
  desktop sidebar   2 lines, ~232 px wide at 14 px
and flags: YouTube's hard rules (100 chars, no < or >), the main keyword landing after the cut,
shouting caps, stacked punctuation, emoji pile-ups, bait words that the video may not back up,
titles too close to each other (a test needs real differences), and repeats of your past titles.
Plain Python 3, no installs. Sends nothing anywhere.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Approximate advance widths for Roboto Medium, in em (1 em = font size in px).
NARROW = set("iIl.,:;'|!j")
SEMI = set('frt()[]-/" ')
WIDE = set('mwMW@%')
CAPS_W = 0.66


def width(text, px):
    w = 0.0
    for ch in text:
        if ch in NARROW: w += 0.25
        elif ch in SEMI: w += 0.34
        elif ch in WIDE: w += 0.85
        elif ch.isupper() or ch.isdigit(): w += CAPS_W if ch.isupper() else 0.56
        elif ord(ch) > 0x2000: w += 1.15        # emoji and symbols
        else: w += 0.54
    return w * px


def visible(title, line_px, font_px, lines=2):
    """Greedy word-wrap; returns what shows and whether it got cut."""
    words, rows, cur = title.split(), [], ''
    for wd in words:
        trial = (cur + ' ' + wd).strip()
        if width(trial, font_px) <= line_px:
            cur = trial
        else:
            rows.append(cur); cur = wd
    rows.append(cur)
    if len(rows) <= lines:
        return title, False
    shown = ' '.join(rows[:lines])
    while shown and width(shown + '...', font_px) > line_px * lines - 4:
        shown = shown[:-1]
    return shown.rstrip() + '...', True


PLACES = [('phone home', 343, 16), ('phone search', 190, 14), ('desktop side', 232, 14)]
BAIT = r"\b(shocking|insane|you won'?t believe|gone wrong|not clickbait|must see|unbelievable|exposed|destroyed)\b"


def words(t):
    return set(re.findall(r"[a-z0-9']+", t.lower())) - {'the', 'a', 'an', 'to', 'of', 'in', 'for', 'i', 'you', 'and', 'is', 'my', 'this'}


def check(title, keyword=None):
    notes, hard = [], False
    n = len(title)
    if not title.strip():
        return True, ['empty'], {}
    if n > 100:
        hard = True; notes.append(f'{n} chars: YouTube allows 100')
    if '<' in title or '>' in title:
        hard = True; notes.append('YouTube rejects < and > in titles')
    views = {name: visible(title, w, px) for name, w, px in PLACES}
    cut = [name for name, (_, c) in views.items() if c]
    if 'phone home' in cut:
        notes.append('cut off even on the phone home feed: shorten')
    if keyword:
        k = keyword.lower()
        if k not in title.lower():
            notes.append(f'main phrase "{keyword}" missing')
        else:
            shown = views['phone search'][0].lower()
            if k not in shown.replace('...', ''):
                notes.append(f'"{keyword}" falls after the cut in phone search: move it forward')
    caps = [w for w in re.findall(r"[A-Za-z']+", title) if len(w) > 2 and w.isupper()]
    if len(caps) > 1:
        notes.append(f'{len(caps)} words in capitals reads as shouting: {" ".join(caps)} (one word max)')
    if re.search(r'[!?]{2,}', title):
        notes.append('stacked ! or ?')
    emoji = [c for c in title if ord(c) > 0x2600]
    if len(emoji) > 1:
        notes.append(f'{len(emoji)} emoji: one at most, usually none')
    if re.search(BAIT, title, re.I):
        notes.append('bait word: only if the video truly delivers it (mismatch kills retention and trust)')
    if title != title.strip() or '  ' in title:
        notes.append('extra spaces')
    if re.search(r'\|', title) and title.count('|') > 1:
        notes.append('several | separators read as SEO stuffing')
    return hard, notes, views


def read_titles(args):
    if len(args) == 1 and args[0] == '-':
        return [l.strip() for l in sys.stdin if l.strip()]
    if len(args) == 1 and Path(args[0]).is_file():
        return [re.sub(r'^\s*\d+[.)]\s*', '', l).strip() for l in Path(args[0]).read_text().splitlines() if l.strip()]
    return [' '.join(args)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd')
    f = sub.add_parser('formulas'); f.add_argument('--lever')
    c = sub.add_parser('check'); c.add_argument('titles', nargs='+'); c.add_argument('--keyword')
    c.add_argument('--past', help='ytapi.py videos --json output, to catch repeats of your own titles')
    a = ap.parse_args()
    if a.cmd == 'formulas':
        for x in json.loads((HERE / 'titles.json').read_text()):
            if a.lever and x['lever'] != a.lever:
                continue
            print(f'{x["id"]:2}. {x["name"]} [{x["lever"]}]  {x["pattern"]}\n    e.g. {x["example"]}\n    when: {x["use"]}')
        return
    if a.cmd != 'check':
        ap.print_help(); return
    titles = read_titles(a.titles)
    past = []
    if a.past and Path(a.past).exists():
        past = [v['title'] for v in json.loads(Path(a.past).read_text())]
    bad = 0
    for i, t in enumerate(titles, 1):
        hard, notes, views = check(t, a.keyword)
        for j, u in enumerate(titles[:i - 1], 1):
            A, B = words(t), words(u)
            if A and B and len(A & B) / len(A | B) > 0.6:
                notes.append(f'too close to #{j}: a test needs different ideas, not reworded ones')
        for p in past:
            A, B = words(t), words(p)
            if A and B and len(A & B) / len(A | B) > 0.7:
                notes.append(f'close to your past title "{p}"')
        flag = 'FAIL' if hard else ('fix ' if notes else 'ok  ')
        bad += bool(notes)
        print(f'{flag} {i:2}. {t}  ({len(t)} chars)')
        for name, (shown, cut) in views.items():
            if cut:
                print(f'          {name:12}: {shown}')
        for n in notes:
            print(f'          - {n}')
    print(f'\n{len(titles) - bad}/{len(titles)} clean.')


if __name__ == '__main__':
    main()
