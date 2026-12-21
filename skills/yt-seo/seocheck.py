#!/usr/bin/env python3
"""seocheck.py - check a description, chapters, tags and hashtags against YouTube's rules, and build meta.json.

  python3 seocheck.py description description.txt --length 12:48 [--words "main phrase, second phrase"]
  python3 seocheck.py tags tags.txt                  one tag a line, or comma separated
  python3 seocheck.py outline captions.srt [--every 30]   the transcript in time blocks, to place chapters
  python3 seocheck.py meta --title "..." --description description.txt --tags tags.txt [--category 22]
                      [--privacy private] [--publish-at 2027-01-05T15:00:00Z] [--thumbnail thumb-a.jpg]
                      [--synthetic] -o meta.json        for ytapi.py upload / update-meta

YouTube's rules checked: 5,000 bytes max, no < or >; chapters start at 0:00, at least 3, ascending,
each 10 s or longer; more than 15 hashtags and YouTube ignores all of them; tags 500 chars in all
(a tag with a space counts 2 extra for its quotes). Good practice checked: main phrase in the first
~120 characters (what shows above "...more" and in search), chapter names a viewer would search,
links not before the first sentence.
Plain Python 3, no installs. Sends nothing anywhere.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'yt-setup'))
import ytlib  # noqa: E402

FOLD = 120


def description(a):
    text = Path(a.file).read_text(encoding='utf-8')
    errs, warns = [], []
    b = len(text.encode('utf-8'))
    if b > 5000: errs.append(f'{b} bytes: YouTube allows 5,000')
    if '<' in text or '>' in text: errs.append('YouTube rejects < and > in descriptions')
    first = text.strip().split('\n')[0]
    fold = text.strip()[:FOLD]
    if re.match(r'\s*(https?://|www\.)', first):
        warns.append('starts with a link: the first line should be a sentence a person would say')
    if a.words:
        phrases = [w.strip() for w in a.words.split(',') if w.strip()]
        if phrases and phrases[0].lower() not in fold.lower():
            warns.append(f'main phrase "{phrases[0]}" is not in the first {FOLD} chars (above "...more")')
        for p in phrases[1:]:
            if p.lower() not in text.lower():
                warns.append(f'"{p}" appears nowhere')
        for p in phrases:
            n = text.lower().count(p.lower())
            if n > 4:
                warns.append(f'"{p}" x{n}: repetition reads as keyword stuffing (YouTube can demote it)')
    chaps = [(ytlib.secs(m.group(1)), m.group(2).strip())
             for m in re.finditer(r'^\s*\(?((?:\d{1,2}:)?\d{1,2}:\d{2})\)?\s*[-–:|]?\s*(.+)$', text, re.M)]
    if chaps:
        if chaps[0][0] != 0: errs.append('first chapter must be 0:00')
        if len(chaps) < 3: errs.append(f'{len(chaps)} chapters: YouTube needs at least 3')
        for (t0, n0), (t1, n1) in zip(chaps, chaps[1:]):
            if t1 <= t0: errs.append(f'chapter "{n1}" is not after "{n0}"')
            elif t1 - t0 < 10: errs.append(f'chapter "{n0}" is {t1 - t0:.0f}s: each needs 10s+')
        if a.length:
            L = ytlib.secs(a.length)
            if chaps[-1][0] > L - 10: errs.append(f'last chapter starts within 10s of the end ({ytlib.clock(L)})')
        for t, n in chaps:
            if len(n) > 50: warns.append(f'chapter "{n[:30]}..." is long: keep names short and searchable')
            if re.fullmatch(r'(intro(duction)?|outro|conclusion|part \d+|section \d+)', n.lower()):
                warns.append(f'chapter "{n}" says nothing: name what happens ("Why the first cake sank")')
    else:
        warns.append('no chapters: add them (they show in search and Google as "key moments")')
    tags = re.findall(r'(?<![\w/])#(\w+)', text)
    if len(tags) > 15: errs.append(f'{len(tags)} hashtags: over 15 and YouTube ignores them all')
    elif len(tags) > 5: warns.append(f'{len(tags)} hashtags: 3 to 5 work best (the first 3 show above the title)')
    elif not tags: warns.append('no hashtags: add 2-3 (the first 3 show above the title)')
    links = re.findall(r'https?://\S+', text)
    print(f'{b} bytes, {len(chaps)} chapters, {len(tags)} hashtags, {len(links)} links')
    print(f'above the fold: "{fold}"')
    for e in errs: print('ERROR ' + e)
    for w in warns: print('fix   ' + w)
    if not errs and not warns: print('all clean')
    sys.exit(1 if errs else 0)


def read_tags(path):
    raw = Path(path).read_text(encoding='utf-8')
    return [t.strip() for t in re.split(r'[,\n]', raw) if t.strip()]


def tags(a):
    ts = read_tags(a.file)
    total = sum(len(t) + (2 if ' ' in t else 0) for t in ts) + max(len(ts) - 1, 0)
    errs = []
    if total > 500: errs.append(f'{total} chars: YouTube allows 500 in all')
    for t in ts:
        if '<' in t or '>' in t: errs.append(f'"{t}" has < or >')
        if len(t) > 100: errs.append(f'"{t[:30]}..." over 100 chars')
    dup = {t.lower() for t in ts if [x.lower() for x in ts].count(t.lower()) > 1}
    print(f'{len(ts)} tags, {total}/500 chars')
    for e in errs: print('ERROR ' + e)
    if dup: print('fix   duplicates: ' + ', '.join(dup))
    print('note  tags matter little for ranking now; they mostly help with misspellings and variants.')
    sys.exit(1 if errs else 0)


def outline(a):
    cues = ytlib.read_transcript(a.file)
    if not cues: sys.exit('no transcript lines found')
    block, start = [], 0
    for s, e, w in cues:
        if s - start >= a.every and block:
            print(f'[{ytlib.clock(start)}] {" ".join(block)}\n'); block, start = [], s
        block.append(w)
    print(f'[{ytlib.clock(start)}] {" ".join(block)}')


def meta(a):
    m = {'title': a.title, 'description': Path(a.description).read_text(encoding='utf-8') if a.description else '',
         'tags': read_tags(a.tags) if a.tags else [], 'categoryId': str(a.category), 'privacy': a.privacy,
         'language': a.language, 'madeForKids': a.kids, 'syntheticMedia': a.synthetic}
    if a.publish_at: m['publishAt'] = a.publish_at
    if a.thumbnail: m['thumbnail'] = a.thumbnail
    if len(a.title) > 100: sys.exit('title over 100 chars')
    Path(a.o).write_text(json.dumps(m, indent=2, ensure_ascii=False))
    print(f'-> {a.o}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd')
    d = sub.add_parser('description'); d.add_argument('file'); d.add_argument('--length'); d.add_argument('--words')
    t = sub.add_parser('tags'); t.add_argument('file')
    o = sub.add_parser('outline'); o.add_argument('file'); o.add_argument('--every', type=float, default=30)
    m = sub.add_parser('meta'); m.add_argument('--title', required=True); m.add_argument('--description')
    m.add_argument('--tags'); m.add_argument('--category', default=22, help='22 People&Blogs, 27 Education, 28 Sci&Tech, 26 Howto, 24 Entertainment, 20 Gaming')
    m.add_argument('--privacy', default='private', choices=['private', 'unlisted', 'public'])
    m.add_argument('--publish-at'); m.add_argument('--thumbnail'); m.add_argument('--language', default='en')
    m.add_argument('--kids', action='store_true'); m.add_argument('--synthetic', action='store_true',
                   help='realistic altered or AI-generated content that viewers could mistake for real')
    m.add_argument('-o', default='meta.json')
    a = ap.parse_args()
    {'description': description, 'tags': tags, 'outline': outline, 'meta': meta}.get(a.cmd, lambda _: ap.print_help())(a)


if __name__ == '__main__':
    main()
