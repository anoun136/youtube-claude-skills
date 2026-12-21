#!/usr/bin/env python3
"""humanize.py - take the AI tells out of a script, description, title or comment reply.

  python3 humanize.py clean draft.txt [-o clean.txt] [--spoken]
      Mechanical fixes: hidden unicode, em/en dashes, stock AI words (swap list), filler (cut list),
      curly quotes, double spaces. --spoken also contracts ("do not" -> "don't") for scripts.
  python3 humanize.py score draft.txt [more.txt ...] [--spoken]
      A 0-100 "sounds human" score per file, and the line-by-line things a person must rewrite:
      "not X, but Y" frames, groups of three, rhetorical "The result?" questions, repeated sentence
      openers, flat sentence rhythm, hedges, flagged phrases, overlong lines to say out loud.

The score is a guide, not a verdict: after cleaning, read it aloud in the user's voice and fix what
still sounds written. Plain Python 3, no installs. Sends nothing anywhere.
"""
import argparse
import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

W = json.loads((Path(__file__).resolve().parent / 'words.json').read_text())
HIDDEN = re.compile('[\u200b\u200c\u200d\u2060\ufeff\u00ad\u202f\u2061-\u2064\u180e]')


def _case(src, rep):
    if src.isupper() and len(src) > 1: return rep.upper()
    if src[:1].isupper(): return rep[:1].upper() + rep[1:]
    return rep


def _sub_words(text, mapping):
    for k in sorted(mapping, key=len, reverse=True):
        text = re.sub(r'\b' + re.escape(k) + r'\b', lambda m: _case(m.group(0), mapping[k]), text, flags=re.I)
    return text


def clean(text, spoken=False):
    text = HIDDEN.sub('', text).replace('\u00a0', ' ')
    text = text.replace('\u2018', "'").replace('\u2019', "'").replace('\u201c', '"').replace('\u201d', '"')
    text = text.replace('\u2026', '...')
    # em/en dashes: a pair around an aside becomes commas; a lone one becomes a period or comma
    text = re.sub(r'\s*[\u2014\u2013]\s*([^\u2014\u2013\n]{1,60}?)\s*[\u2014\u2013]\s*', r', \1, ', text)
    def lone(m):
        nxt = m.group(1)
        return '. ' + nxt.upper() if len(nxt) and nxt.isalpha() else ', ' + nxt
    text = re.sub(r'\s*[\u2014\u2013]\s*(\w?)', lone, text)
    text = re.sub(r'(?<=\w) -- (?=\w)', ', ', text)
    for c in sorted(W['cut'], key=len, reverse=True):
        text = re.sub(r'(?i)\b' + re.escape(c) + r'\s*', '', text)
    text = _sub_words(text, W['swap'])
    if spoken:
        text = _sub_words(text, W['contract'])
    text = re.sub(r'(^|[.!?]\s+)([a-z])', lambda m: m.group(1) + m.group(2).upper(), text)  # recapitalise after cuts
    text = re.sub(r'([.!?])[ \t]*[.,](?=\s|$)', r'\1', text)        # "key. ." left by a cut sentence
    text = re.sub(r'(?m)^[ \t]*[.,][ \t]*', '', text)
    text = re.sub(r' ,', ',', text)
    text = re.sub(r',\s*,', ',', text)
    text = re.sub(r'[ \t]{2,}', ' ', text)
    return text


def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.!?])\s+|\n+', text) if len(s.strip().split()) >= 2]


def score(text, spoken=False):
    words = re.findall(r"[A-Za-z']+", text)
    n = max(len(words), 1)
    low = text.lower()
    issues = []
    stock = sum(len(re.findall(r'\b' + re.escape(k) + r'\b', low)) for k in W['swap'])
    filler = sum(low.count(c) for c in W['cut'])
    flagged = [(f, low.count(f)) for f in W['flag'] if f in low]
    dashes = len(re.findall('[\u2014\u2013]', text))
    hidden = len(HIDDEN.findall(text))
    sents = sentences(text)
    lens = [len(s.split()) for s in sents]
    burst = statistics.pstdev(lens) / statistics.mean(lens) if len(lens) > 3 else 0.6
    openers = Counter(s.split()[0].lower().strip(',') for s in sents if s.split())
    rep_open = [(w, c) for w, c in openers.items() if c >= 3 and c / max(len(sents), 1) > 0.15 and w not in ('i', 'you')]
    for s in sents:
        sl = s.lower()
        if re.search(r"\b(not (just|only|about)|isn't (just|about)|it's not)\b.*\b(but|it's)\b", sl):
            issues.append(('not-X-but-Y frame', s))
        if re.search(r'\b\w+(?: \w+)?, \w+(?: \w+)?,? and \w+(?: \w+)?[.!]?$', sl) and len(s.split()) < 18:
            issues.append(('group of three', s))
        if re.match(r'^(the (result|catch|kicker|best part|truth|answer|secret)|why|so what)\?', sl):
            issues.append(('setup question', s))
        if re.search(r'\b(may|might|could) (potentially|possibly)\b|\barguably\b|\bperhaps\b', sl):
            issues.append(('hedge', s))
        if spoken and len(s.split()) > 28:
            issues.append((f'{len(s.split())} words: hard to say in one breath', s))
    pts = 100
    pts -= min(30, (stock + filler) / n * 100 * 6)
    pts -= min(15, dashes * 3)
    pts -= min(10, hidden * 5)
    pts -= min(15, sum(c for _, c in flagged) * 3)
    pts -= min(15, len([i for i in issues if i[0] in ('not-X-but-Y frame', 'group of three', 'setup question')]) * 3)
    pts -= 10 if burst < 0.35 and len(lens) > 5 else 0
    pts -= min(10, len(rep_open) * 4)
    if spoken:
        contractable = sum(len(re.findall(r'\b' + re.escape(k) + r'\b', low)) for k in W['contract'])
        pts -= min(10, contractable * 2)
    return max(0, round(pts)), {'words': n, 'stock_words': stock, 'filler': filler, 'dashes': dashes,
                                'hidden_chars': hidden, 'flagged': flagged, 'rhythm': round(burst, 2),
                                'repeated_openers': rep_open, 'issues': issues}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd')
    c = sub.add_parser('clean'); c.add_argument('file'); c.add_argument('-o'); c.add_argument('--spoken', action='store_true')
    s = sub.add_parser('score'); s.add_argument('files', nargs='+'); s.add_argument('--spoken', action='store_true')
    a = ap.parse_args()
    if a.cmd == 'clean':
        src = sys.stdin.read() if a.file == '-' else Path(a.file).read_text(encoding='utf-8')
        out = clean(src, a.spoken)
        if a.o:
            Path(a.o).write_text(out, encoding='utf-8'); print(f'-> {a.o}')
        else:
            sys.stdout.write(out)
    elif a.cmd == 'score':
        for f in a.files:
            pts, d = score(Path(f).read_text(encoding='utf-8'), a.spoken)
            print(f'{f}: {pts}/100 human  ({d["words"]} words, rhythm {d["rhythm"]} - under 0.35 is robotic-flat)')
            print(f'   stock AI words {d["stock_words"]}, filler {d["filler"]}, dashes {d["dashes"]}, hidden chars {d["hidden_chars"]}')
            if d['flagged']:
                print('   phrases to rewrite: ' + ', '.join(f'"{p}" x{c}' for p, c in d['flagged']))
            if d['repeated_openers']:
                print('   too many sentences start with: ' + ', '.join(f'"{w}" x{c}' for w, c in d['repeated_openers']))
            for kind, sent in d['issues'][:15]:
                print(f'   [{kind}] {sent[:140]}')
    else:
        ap.print_help()


if __name__ == '__main__':
    main()
