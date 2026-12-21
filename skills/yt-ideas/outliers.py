#!/usr/bin/env python3
"""outliers.py - rank videos by how far they beat their OWN channel's normal, age- and format-adjusted.

  python3 outliers.py videos.tsv [--top 15] [--min-days 3] [--md ideas-raw.md]

videos.tsv comes from `ytapi.py channel-videos @handle --tsv videos.tsv` (run once per channel), with
columns: channel subs published days views seconds title url. A hand-made file with just
"channel views title url" (tab separated) works too; age and format are then ignored.

Why this works: a small channel's 40k-view video that normally gets 4k is a stronger idea signal
than a big channel's 400k video that normally gets 1M. Shorts and long videos get separate baselines,
and videos under 30 days old are compared with what that channel's videos usually have at that age.
It also reports which title shapes over-perform across the niche.
Plain Python 3, no installs. Sends nothing anywhere.
"""
import argparse
import csv
import math
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

SHAPES = [
    ('number list', r'^\d+\s|\b\d+ (things|ways|mistakes|tips|reasons|hidden)\b'),
    ('vs / comparison', r'\bvs\.?\b|\bversus\b'),
    ('price', r'\$\d'),
    ('I tried / experiment', r'\bi (tried|tested|spent|quit|built|made|bought|lived|ate|copied)\b'),
    ('question', r'\?$'),
    ('how / why', r'^(how|why)\b'),
    ('time-bound', r'\b\d+ (days?|hours?|weeks?|months?|minutes?|years?)\b'),
    ('negative / warning', r"\b(stop|don'?t|never|worst|mistake|wrong|avoid|fail)\b"),
    ('truth / secret', r'\b(truth|secret|nobody|hidden|actually|really)\b'),
]


def load(path):
    rows = []
    with open(path, encoding='utf-8') as f:
        rd = csv.reader(f, delimiter='\t')
        head = next(rd)
        full = 'seconds' in head
        for r in rd:
            if not r or len(r) < 4:
                continue
            try:
                if full:
                    ch, subs, pub, days, views, secs, title, url = r[:8]
                    rows.append({'channel': ch, 'days': int(days), 'views': int(views), 'seconds': int(secs),
                                 'title': title, 'url': url, 'published': pub})
                else:
                    ch, views, title, url = r[:4]
                    rows.append({'channel': ch, 'days': 60, 'views': num(views),
                                 'seconds': 600, 'title': title, 'url': url, 'published': ''})
            except ValueError:
                continue
    seen, out = set(), []
    for r in rows:
        if r['url'] not in seen:
            seen.add(r['url']); out.append(r)
    return out


def num(v):
    v = v.strip().upper().replace(',', '').replace('VIEWS', '').strip()
    mult = {'K': 1e3, 'M': 1e6, 'B': 1e9}.get(v[-1:], 1)
    try:
        return int(float(v.rstrip('KMB')) * mult)
    except ValueError:
        return 0


def age_factor(days):
    """Share of its eventual views a video typically has at this age (rough YouTube decay curve)."""
    return min(1.0, math.log1p(days) / math.log1p(30))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('tsv'); ap.add_argument('--top', type=int, default=15); ap.add_argument('--min-days', type=int, default=3)
    ap.add_argument('--md')
    a = ap.parse_args()
    rows = [r for r in load(a.tsv) if r['days'] >= a.min_days]
    if not rows:
        sys.exit('no videos to rank')
    groups = defaultdict(list)
    for r in rows:
        r['format'] = 'Short' if r['seconds'] <= 180 else 'long'
        groups[(r['channel'], r['format'])].append(r)
    for key, vs in groups.items():
        base = [v['views'] / age_factor(v['days']) for v in vs]
        med = statistics.median(base) if base else 1
        for v in vs:
            expected = max(med * age_factor(v['days']), 1)
            v['score'] = v['views'] / expected
            v['baseline'] = med
            v['n'] = len(vs)
    ranked = sorted((r for r in rows if r['n'] >= 5), key=lambda r: r['score'], reverse=True)
    thin = {k[0] for k, v in groups.items() if len(v) < 5}
    lines = [f'# Outliers: {len(rows)} videos from {len({r["channel"] for r in rows})} channels', '',
             '| x normal | views | format | channel | title |', '|---:|---:|---|---|---|']
    for r in ranked[:a.top]:
        lines.append(f'| {r["score"]:.1f}x | {r["views"]:,} | {r["format"]} | {r["channel"]} | [{r["title"]}]({r["url"]}) |')
    # which title shapes over-perform
    shape_scores = defaultdict(list)
    for r in rows:
        if r['n'] < 5:
            continue
        hit = False
        for name, rx in SHAPES:
            if re.search(rx, r['title'], re.I):
                shape_scores[name].append(r['score']); hit = True
        if not hit:
            shape_scores['plain statement'].append(r['score'])
    lines += ['', '## Title shapes in this niche (median x normal, how many)', '']
    for name, sc in sorted(shape_scores.items(), key=lambda kv: -statistics.median(kv[1])):
        if len(sc) >= 3:
            lines.append(f'- {name}: {statistics.median(sc):.2f}x over {len(sc)} videos')
    if thin:
        lines += ['', f'_Too few videos to judge (need 5+ per format): {", ".join(sorted(thin))}_']
    text = '\n'.join(lines) + '\n'
    print(text)
    if a.md:
        Path(a.md).write_text(text); print(f'-> {a.md}')


if __name__ == '__main__':
    main()
