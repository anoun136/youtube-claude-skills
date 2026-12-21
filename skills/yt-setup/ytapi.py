#!/usr/bin/env python3
"""ytapi.py - the yt-* skills' one door to YouTube: the official Data API v3 and Analytics API v2.

Plain Python 3, no installs. Talks only to Google's own endpoints, with an OAuth token the
channel owner grants in their own browser. Credentials live in ~/.claude/youtube/ (chmod 600).

READ (safe, run any time)
  doctor                          what is installed and connected
  auth                            open Google's consent page; the owner signs in there themselves
  whoami                          the connected channel
  videos [--limit 50] [--json]    your uploads, newest first, with views and length
  video ID                        one video's details and stats
  retention ID [--out curve.txt]  the exact audience retention curve (100 points), vs similar videos
  captions ID [--out file.srt]    download your own video's captions (falls back to auto captions)
  comments [--video ID] [--days 14] [--unreplied] [--out comments.json]
  stats [--days 7] [--out report.md]      this period vs the one before, per video, traffic, formats
  audience [--days 90]            views by weekday, top countries, age and gender
  search-terms [--days 28]        what people typed into YouTube search to find you
  channel-videos HANDLE_OR_ID [--limit 30] [--tsv out.tsv]   any public channel's recent videos

WRITE (each needs --yes; the skill only adds --yes after the owner said yes in chat)
  reply --drafts comments.json --yes          post replies whose "approved" is true
  update-meta ID --meta meta.json --yes        change title / description / tags of a video
  upload FILE --meta meta.json --yes           upload (private unless meta says otherwise)
  thumbnail ID FILE --yes                      set a custom thumbnail

Never deletes, hides, reports or blocks anything: there is no command for it on purpose.
"""
import argparse
import base64
import datetime
import hashlib
import http.server
import json
import os
import secrets
import shutil
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ytlib  # noqa: E402

CLIENT = ytlib.HOME / 'client_secret.json'
TOKEN = ytlib.HOME / 'token.json'
SCOPES = [
    'https://www.googleapis.com/auth/youtube.force-ssl',      # read, comments, captions, metadata
    'https://www.googleapis.com/auth/youtube.upload',
    'https://www.googleapis.com/auth/yt-analytics.readonly',
]
DATA = 'https://www.googleapis.com/youtube/v3/'
UPLOAD = 'https://www.googleapis.com/upload/youtube/v3/'
ANALYTICS = 'https://youtubeanalytics.googleapis.com/v2/reports'


class ApiError(Exception):
    pass


# ---------------------------------------------------------------- auth

def _client():
    if not CLIENT.exists():
        raise ApiError(f'No OAuth client yet. Put the Desktop-app client JSON from Google Cloud at {CLIENT} '
                       '(see yt-setup SKILL.md, "Connect the API").')
    c = json.loads(CLIENT.read_text())
    c = c.get('installed') or c.get('web') or c
    return c['client_id'], c['client_secret']


def _save_token(tok):
    ytlib.ensure_home()
    TOKEN.write_text(json.dumps(tok, indent=2))
    os.chmod(TOKEN, 0o600)


def auth(_args):
    cid, csec = _client()
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b'=').decode()
    state = secrets.token_urlsafe(16)
    got = {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            got.update({k: v[0] for k, v in q.items()})
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            msg = 'Connected. You can close this tab.' if 'code' in got else 'Not connected: ' + got.get('error', '?')
            self.wfile.write(f'<h2 style="font-family:sans-serif">{msg}</h2>'.encode())

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(('127.0.0.1', 0), H)
    redirect = f'http://127.0.0.1:{srv.server_port}'
    url = 'https://accounts.google.com/o/oauth2/v2/auth?' + urllib.parse.urlencode({
        'client_id': cid, 'redirect_uri': redirect, 'response_type': 'code', 'scope': ' '.join(SCOPES),
        'access_type': 'offline', 'prompt': 'consent', 'state': state,
        'code_challenge': challenge, 'code_challenge_method': 'S256'})
    print('Opening Google sign-in. The channel owner signs in and allows access there (nobody else types the password).')
    print('If no browser opens, open this link yourself:\n' + url, flush=True)
    webbrowser.open(url)
    srv.timeout = 300
    while 'code' not in got and 'error' not in got:
        srv.handle_request()
    if got.get('state') != state or 'code' not in got:
        raise ApiError('Sign-in did not finish: ' + got.get('error', 'state mismatch'))
    tok = _post_form('https://oauth2.googleapis.com/token', {
        'code': got['code'], 'client_id': cid, 'client_secret': csec, 'redirect_uri': redirect,
        'grant_type': 'authorization_code', 'code_verifier': verifier})
    tok['expires_at'] = time.time() + tok.get('expires_in', 3600) - 60
    _save_token(tok)
    me = whoami(None, quiet=True)
    print(f'Connected to "{me["snippet"]["title"]}" ({me["id"]}). Token saved to {TOKEN} (owner-only permissions).')


def _post_form(url, fields):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(fields).encode(), method='POST')
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise ApiError(f'token endpoint: {e.code} {e.read().decode(errors="replace")[:300]}')


def _access_token():
    if not TOKEN.exists():
        raise ApiError('Not connected. Run: ytapi.py auth   (the owner signs in to Google in their browser)')
    tok = json.loads(TOKEN.read_text())
    if time.time() < tok.get('expires_at', 0):
        return tok['access_token']
    if not tok.get('refresh_token'):
        raise ApiError('Token expired and no refresh token. Run ytapi.py auth again.')
    cid, csec = _client()
    try:
        new = _post_form('https://oauth2.googleapis.com/token', {
            'client_id': cid, 'client_secret': csec, 'refresh_token': tok['refresh_token'],
            'grant_type': 'refresh_token'})
    except ApiError as e:
        if 'invalid_grant' in str(e):
            raise ApiError('Google revoked the token (an OAuth app left in "Testing" mode expires tokens after '
                           '7 days). Run ytapi.py auth again, or set the app to "In production" in Google Cloud.')
        raise
    tok.update(new)
    tok['expires_at'] = time.time() + new.get('expires_in', 3600) - 60
    _save_token(tok)
    return tok['access_token']


# ---------------------------------------------------------------- http

def call(method, url, params=None, body=None, raw=None, ctype=None, accept_json=True, retry=True):
    if params:
        url += ('&' if '?' in url else '?') + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    headers = {'Authorization': 'Bearer ' + _access_token()}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers['Content-Type'] = 'application/json'
    elif raw is not None:
        data = raw
        headers['Content-Type'] = ctype or 'application/octet-stream'
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            payload = r.read()
            return json.loads(payload) if accept_json and payload else payload
    except urllib.error.HTTPError as e:
        text = e.read().decode(errors='replace')
        if e.code == 401 and retry:
            tok = json.loads(TOKEN.read_text()); tok['expires_at'] = 0; _save_token(tok)
            return call(method, url, None, body, raw, ctype, accept_json, retry=False)
        if e.code in (500, 503) and retry:
            time.sleep(3)
            return call(method, url, None, body, raw, ctype, accept_json, retry=False)
        try:
            err = json.loads(text)['error']
            reason = (err.get('errors') or [{}])[0].get('reason', '')
            msg = f'{e.code} {reason}: {err.get("message")}'
        except Exception:
            msg = f'{e.code}: {text[:300]}'
        if 'quota' in msg.lower():
            msg += '\n(Daily API quota used up: it resets at midnight Pacific time. Reads are cheap; ' \
                   'uploads and search are expensive.)'
        raise ApiError(msg)


def get(path, **params):
    return call('GET', DATA + path, params)


def report(start, end, metrics, dimensions=None, filters=None, sort=None, max_results=None):
    r = call('GET', ANALYTICS, {'ids': 'channel==MINE', 'startDate': start, 'endDate': end, 'metrics': metrics,
                               'dimensions': dimensions, 'filters': filters, 'sort': sort,
                               'maxResults': max_results})
    cols = [h['name'] for h in r.get('columnHeaders', [])]
    return [dict(zip(cols, row)) for row in r.get('rows', []) or []]


def pages(path, key='items', limit=None, **params):
    out, token = [], None
    while True:
        r = get(path, pageToken=token, **params)
        out += r.get(key, [])
        token = r.get('nextPageToken')
        if not token or (limit and len(out) >= limit):
            return out[:limit] if limit else out


# ---------------------------------------------------------------- helpers

def _me_cache():
    p = ytlib.HOME / 'me.json'
    me = ytlib.load_json(p, None)
    if not me or me.get('_at', 0) < time.time() - 86400:
        items = get('channels', part='snippet,contentDetails,statistics', mine='true').get('items', [])
        if not items:
            raise ApiError('This Google account has no YouTube channel (or picked the wrong brand account at sign-in).')
        me = items[0]; me['_at'] = time.time()
        ytlib.save_json(p, me)
    return me


def _videos_by_id(ids, parts='snippet,contentDetails,statistics,status'):
    out = {}
    ids = list(dict.fromkeys(ids))
    for i in range(0, len(ids), 50):
        for v in get('videos', part=parts, id=','.join(ids[i:i + 50])).get('items', []):
            out[v['id']] = v
    return out


def _upload_ids(playlist, limit):
    items = pages('playlistItems', part='contentDetails', playlistId=playlist, maxResults=50, limit=limit)
    return [i['contentDetails']['videoId'] for i in items]


def _row(v):
    s, st, cd = v['snippet'], v.get('statistics', {}), v['contentDetails']
    dur = ytlib.iso_duration(cd.get('duration'))
    pub = s['publishedAt'][:10]
    days = max(1, (datetime.date.today() - datetime.date.fromisoformat(pub)).days)
    return {'id': v['id'], 'title': s['title'], 'published': pub, 'days': days, 'seconds': dur,
            'length': ytlib.clock(dur), 'short': dur <= 180, 'views': int(st.get('viewCount', 0)),
            'likes': int(st.get('likeCount', 0)), 'comments': int(st.get('commentCount', 0)),
            'privacy': v.get('status', {}).get('privacyStatus', ''), 'url': f'https://youtu.be/{v["id"]}'}


def _days_ago(n):
    return (datetime.date.today() - datetime.timedelta(days=n)).isoformat()


def _need_yes(args, what):
    if not getattr(args, 'yes', False):
        raise ApiError(f'{what} changes your channel. Re-run with --yes only after the owner approved it in chat.')


# ---------------------------------------------------------------- commands

def doctor(_args):
    ok = lambda b: 'ok ' if b else '-- '
    print(ok(sys.version_info >= (3, 8)) + f'python {sys.version.split()[0]}')
    import ffx
    ff = ffx.FFMPEG
    print(ok(ff) + ('ffmpeg ' + ff if ff else 'ffmpeg missing (needed by yt-thumb, yt-shorts). Mac: brew install ffmpeg-full'))
    if ff:
        filt = subprocess.run([ff, '-hide_banner', '-filters'], capture_output=True, text=True).stdout
        for name, use in [('drawtext', 'thumbnail words'), ('subtitles', 'burned-in captions'),
                          ('ass', 'styled captions'), ('loudnorm', 'audio levels')]:
            have = f' {name} ' in filt
            print('   ' + ok(have) + f'{name:9} ({use})' + ('' if have else ' - needs a full build. Mac: brew install ffmpeg-full'))
    say = shutil.which('say')
    print(ok(say) + 'macOS say (scratch voiceover for yt-shorts create)' + ('' if say else ': not on this system'))
    print(ok(ytlib.HOME.exists()) + f'home {ytlib.HOME}')
    for f, why in [(ytlib.CHANNEL, 'channel profile'), (ytlib.VOICE, 'your voice'), (ytlib.NOTES, 'retention notes')]:
        print('   ' + ok(f.exists()) + f'{f.name:20} {why}')
    print(ok(CLIENT.exists()) + 'OAuth client  ' + ('' if CLIENT.exists() else '(not set up: API features use Chrome fallback)'))
    if TOKEN.exists():
        try:
            me = _me_cache()
            print(ok(True) + f'connected: {me["snippet"]["title"]} ({me["statistics"].get("subscriberCount", "?")} subscribers)')
        except ApiError as e:
            print(ok(False) + f'token present but failing: {e}')
    else:
        print(ok(False) + 'not connected (run: ytapi.py auth)')


def whoami(_args, quiet=False):
    me = _me_cache()
    if not quiet:
        s, st = me['snippet'], me['statistics']
        print(f'{s["title"]}  {s.get("customUrl", "")}  id={me["id"]}')
        print(f'{st.get("subscriberCount", "hidden")} subscribers, {st.get("videoCount")} videos, {st.get("viewCount")} views')
    return me


def videos(args):
    me = _me_cache()
    ids = _upload_ids(me['contentDetails']['relatedPlaylists']['uploads'], args.limit)
    rows = [_row(v) for v in _videos_by_id(ids).values()]
    rows.sort(key=lambda r: r['published'], reverse=True)
    if args.shorts:
        rows = [r for r in rows if r['short']]
    if args.long:
        rows = [r for r in rows if not r['short']]
    if args.json:
        print(json.dumps(rows, indent=2)); return
    for r in rows:
        print(f'{r["id"]}  {r["published"]}  {r["length"]:>7}  {r["views"]:>9,} views  '
              f'{"S " if r["short"] else "  "}{r["privacy"][:3]}  {r["title"]}')
    print(f'\n{len(rows)} videos (S = 3 min or under, probably a Short)')


def video(args):
    v = _videos_by_id([args.id]).get(args.id)
    if not v:
        raise ApiError('no such video, or not visible to this account')
    print(json.dumps(_row(v) | {'description': v['snippet'].get('description', ''),
                                'tags': v['snippet'].get('tags', [])}, indent=2))


def retention(args):
    v = _videos_by_id([args.id]).get(args.id)
    if not v:
        raise ApiError('no such video')
    r = _row(v)
    rows = report(r['published'], ytlib.today(), 'audienceWatchRatio,relativeRetentionPerformance',
                  dimensions='elapsedVideoTimeRatio', filters=f'video=={args.id}', sort='elapsedVideoTimeRatio')
    if not rows:
        raise ApiError('YouTube has no retention data for this video yet (too new or too few views).')
    out = args.out or str(ytlib.project(r['title']) / 'curve.txt')
    with open(out, 'w') as f:
        f.write(f'# {r["title"]} | {args.id} | {r["length"]} | views {r["views"]}\n'
                '# time  percent_watching  vs_similar_videos(0-100, 50=typical)\n')
        for row in rows:
            t = row['elapsedVideoTimeRatio'] * r['seconds']
            f.write(f'{ytlib.clock(t)} {row["audienceWatchRatio"] * 100:.1f}% '
                    f'{row["relativeRetentionPerformance"] * 100:.0f}\n')
    avg = sum(x['audienceWatchRatio'] for x in rows) / len(rows) * 100
    rel = statistics.median(x['relativeRetentionPerformance'] for x in rows) * 100
    print(f'{r["title"]} ({r["length"]}): {len(rows)} points written to {out}')
    print(f'average still watching across the video ~{avg:.0f}%, vs similar-length videos: {rel:.0f}/100 (50 = typical)')


def captions(args):
    tracks = get('captions', part='snippet', videoId=args.id).get('items', [])
    if not tracks:
        raise ApiError('no caption tracks. Use YouTube "Show transcript" and paste it to a file instead.')
    def rank(t):
        s = t['snippet']
        return (s.get('language', '').startswith(args.lang) is False, s.get('trackKind') == 'asr', s.get('isDraft', False))
    t = sorted(tracks, key=rank)[0]
    try:
        body = call('GET', DATA + 'captions/' + t['id'], {'tfmt': 'srt'}, accept_json=False)
    except ApiError as e:
        raise ApiError(f'{e}\n(YouTube only lets the owner download captions; third-party tracks may be locked. '
                       'Fallback: Studio > Subtitles > download .srt, or "Show transcript".)')
    out = args.out or f'{args.id}.srt'
    Path(out).write_bytes(body)
    print(f'{t["snippet"].get("language")} {t["snippet"].get("trackKind")} captions -> {out}')


def _thread_rows(threads, me_id, unreplied):
    rows = []
    for th in threads:
        top = th['snippet']['topLevelComment']
        ts = top['snippet']
        if ts.get('authorChannelId', {}).get('value') == me_id:
            continue
        replies = th.get('replies', {}).get('comments', [])
        if th['snippet'].get('totalReplyCount', 0) > len(replies):
            replies = pages('comments', part='snippet', parentId=top['id'], maxResults=100, textFormat='plainText')
        mine = any(c['snippet'].get('authorChannelId', {}).get('value') == me_id for c in replies)
        if unreplied and mine:
            continue
        rows.append({'id': top['id'], 'video': ts.get('videoId', ''), 'author': ts.get('authorDisplayName', ''),
                     'text': ts.get('textOriginal') or ts.get('textDisplay', ''), 'likes': ts.get('likeCount', 0),
                     'published': ts.get('publishedAt', '')[:16].replace('T', ' '),
                     'replied': mine, 'others_replied': len(replies),
                     'group': '', 'reply': '', 'approved': False})
    return rows


def comments(args):
    me = _me_cache()
    since = (datetime.datetime.utcnow() - datetime.timedelta(days=args.days)).isoformat() + 'Z'
    params = dict(part='snippet,replies', maxResults=100, order='time', textFormat='plainText')
    if args.video:
        params['videoId'] = args.video
    else:
        params['allThreadsRelatedToChannelId'] = me['id']
    threads, token = [], None
    while True:
        r = get('commentThreads', pageToken=token, **params)
        batch = r.get('items', [])
        threads += [t for t in batch if t['snippet']['topLevelComment']['snippet']['publishedAt'] >= since]
        token = r.get('nextPageToken')
        if not token or (batch and batch[-1]['snippet']['topLevelComment']['snippet']['publishedAt'] < since):
            break
    rows = _thread_rows(threads, me['id'], args.unreplied)
    ledger = ytlib.load_json(ytlib.LEDGER, {})
    rows = [r for r in rows if r['id'] not in ledger]
    titles = {k: v['snippet']['title'] for k, v in _videos_by_id({r['video'] for r in rows if r['video']}, 'snippet').items()}
    for r in rows:
        r['video_title'] = titles.get(r['video'], '')
    out = args.out or str(ytlib.HOME / f'comments-{ytlib.today()}.json')
    ytlib.save_json(out, rows)
    print(f'{len(rows)} comments{" without your reply" if args.unreplied else ""} from the last {args.days} days -> {out}')
    for r in rows[:args.show]:
        print(f'- [{r["video_title"][:40]}] {r["author"]}: {r["text"][:140]!r}')


def reply(args):
    _need_yes(args, 'Posting replies')
    rows = ytlib.load_json(args.drafts, [])
    todo = [r for r in rows if r.get('approved') and r.get('reply', '').strip() and not r.get('posted')]
    ledger = ytlib.load_json(ytlib.LEDGER, {})
    done = 0
    for r in todo:
        if r['id'] in ledger:
            r['posted'] = ledger[r['id']]; continue
        res = call('POST', DATA + 'comments', {'part': 'snippet'},
                   body={'snippet': {'parentId': r['id'], 'textOriginal': r['reply'].strip()}})
        r['posted'] = res.get('id', True)
        ledger[r['id']] = {'reply_id': res.get('id'), 'at': ytlib.today(), 'text': r['reply'][:200]}
        ytlib.save_json(ytlib.LEDGER, ledger)
        ytlib.save_json(args.drafts, rows)
        done += 1
        print(f'posted -> {r["author"]}: {r["reply"][:80]!r}')
        time.sleep(args.pace)
    print(f'{done} replies posted. {len(rows) - len(todo)} left unposted (not approved or empty).')


def update_meta(args):
    _need_yes(args, 'Changing video details')
    meta = json.loads(Path(args.meta).read_text())
    v = _videos_by_id([args.id], 'snippet').get(args.id)
    if not v:
        raise ApiError('no such video')
    sn = v['snippet']
    body = {'id': args.id, 'snippet': {'title': meta.get('title', sn['title']),
                                       'description': meta.get('description', sn.get('description', '')),
                                       'tags': meta.get('tags', sn.get('tags', [])),
                                       'categoryId': meta.get('categoryId', sn['categoryId']),
                                       'defaultLanguage': meta.get('defaultLanguage', sn.get('defaultLanguage'))}}
    body['snippet'] = {k: v for k, v in body['snippet'].items() if v is not None}
    ytlib.save_json(ytlib.HOME / 'backups' / f'{args.id}-{int(time.time())}.json', sn)
    call('PUT', DATA + 'videos', {'part': 'snippet'}, body=body)
    print(f'updated {args.id} (previous details backed up in {ytlib.HOME / "backups"})')


def upload(args):
    _need_yes(args, 'Uploading')
    meta = json.loads(Path(args.meta).read_text())
    f = Path(args.file)
    size = f.stat().st_size
    status = {'privacyStatus': meta.get('privacy', 'private'),
              'selfDeclaredMadeForKids': bool(meta.get('madeForKids', False)),
              'containsSyntheticMedia': bool(meta.get('syntheticMedia', False))}
    if meta.get('publishAt'):
        status['privacyStatus'] = 'private'
        status['publishAt'] = meta['publishAt']
    body = {'snippet': {'title': meta['title'], 'description': meta.get('description', ''),
                        'tags': meta.get('tags', []), 'categoryId': str(meta.get('categoryId', 22)),
                        'defaultLanguage': meta.get('language', 'en'),
                        'defaultAudioLanguage': meta.get('language', 'en')},
            'status': status}
    req = urllib.request.Request(UPLOAD + 'videos?uploadType=resumable&part=snippet,status',
                                 data=json.dumps(body).encode(), method='POST', headers={
                                     'Authorization': 'Bearer ' + _access_token(),
                                     'Content-Type': 'application/json; charset=UTF-8',
                                     'X-Upload-Content-Length': str(size), 'X-Upload-Content-Type': 'video/*'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            session = r.headers['Location']
    except urllib.error.HTTPError as e:
        raise ApiError(f'upload start: {e.code} {e.read().decode(errors="replace")[:400]}')
    chunk, pos, result = 8 * 1024 * 1024, 0, None
    with f.open('rb') as fh:
        while pos < size:
            fh.seek(pos)
            data = fh.read(chunk)
            end = pos + len(data) - 1
            put = urllib.request.Request(session, data=data, method='PUT', headers={
                'Authorization': 'Bearer ' + _access_token(), 'Content-Length': str(len(data)),
                'Content-Range': f'bytes {pos}-{end}/{size}'})
            try:
                with urllib.request.urlopen(put, timeout=600) as r:
                    result = json.loads(r.read()); pos = size
            except urllib.error.HTTPError as e:
                if e.code == 308:
                    rng = e.headers.get('Range')
                    pos = int(rng.split('-')[1]) + 1 if rng else pos
                    print(f'  {pos * 100 // size}% uploaded', flush=True)
                else:
                    raise ApiError(f'upload: {e.code} {e.read().decode(errors="replace")[:400]}')
    vid = result['id']
    print(f'uploaded: https://youtu.be/{vid}  status={result["status"]["privacyStatus"]}'
          + (f' publishes {status["publishAt"]}' if status.get('publishAt') else ''))
    print('Note: apps Google has not audited can only upload as private; switch it to public in Studio if needed.')
    if meta.get('thumbnail'):
        args.id, args.file = vid, meta['thumbnail']
        thumbnail(args)
    return vid


def thumbnail(args):
    _need_yes(args, 'Setting a thumbnail')
    data = Path(args.file).read_bytes()
    if len(data) > 2 * 1024 * 1024:
        raise ApiError('thumbnail is over 2 MB')
    ctype = 'image/png' if args.file.lower().endswith('.png') else 'image/jpeg'
    call('POST', UPLOAD + 'thumbnails/set', {'videoId': args.id, 'uploadType': 'media'}, raw=data, ctype=ctype)
    print(f'thumbnail set on {args.id} (custom thumbnails need a phone-verified channel)')


def _period(days, offset=0):
    end = datetime.date.today() - datetime.timedelta(days=1 + offset)   # analytics lag ~1-2 days
    start = end - datetime.timedelta(days=days - 1)
    return start.isoformat(), end.isoformat()


def stats(args):
    me = _me_cache()
    m = 'views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,subscribersLost,likes,comments,shares'
    cur, prev = _period(args.days), _period(args.days, args.days)
    a = (report(*cur, m) or [{}])[0]
    b = (report(*prev, m) or [{}])[0]
    lines = [f'# {me["snippet"]["title"]}: {cur[0]} to {cur[1]} (vs {prev[0]} to {prev[1]})', '',
             '| metric | this period | before | change |', '|---|---:|---:|---:|']
    names = {'views': 'views', 'estimatedMinutesWatched': 'watch hours', 'averageViewDuration': 'avg view (s)',
             'averageViewPercentage': 'avg % viewed', 'subscribersGained': 'subs gained',
             'subscribersLost': 'subs lost', 'likes': 'likes', 'comments': 'comments', 'shares': 'shares'}
    for k, label in names.items():
        x, y = a.get(k, 0) or 0, b.get(k, 0) or 0
        if k == 'estimatedMinutesWatched':
            x, y = x / 60, y / 60
        ch = f'{(x - y) / y * 100:+.0f}%' if y else 'new'
        lines.append(f'| {label} | {x:,.1f} | {y:,.1f} | {ch} |')
    try:
        fmt = report(*cur, 'views,estimatedMinutesWatched,averageViewPercentage', dimensions='creatorContentType')
        lines += ['', '## By format', '', '| format | views | watch hours | avg % viewed |', '|---|---:|---:|---:|']
        for r in fmt:
            lines.append(f'| {r["creatorContentType"]} | {r["views"]:,} | {r["estimatedMinutesWatched"] / 60:,.1f} | {r["averageViewPercentage"]:.0f}% |')
    except ApiError:
        pass
    src = report(*cur, 'views,estimatedMinutesWatched', dimensions='insightTrafficSourceType', sort='-views')
    lines += ['', '## Where views came from', '', '| source | views | watch hours |', '|---|---:|---:|']
    for r in src:
        lines.append(f'| {r["insightTrafficSourceType"]} | {r["views"]:,} | {r["estimatedMinutesWatched"] / 60:,.1f} |')
    per = report(*cur, 'views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained',
                 dimensions='video', sort='-views', max_results=25)
    info = _videos_by_id([r['video'] for r in per])
    lines += ['', '## Videos this period', '', '| video | published | length | views | avg % viewed | avg view | subs |',
              '|---|---|---:|---:|---:|---:|---:|']
    for r in per:
        v = info.get(r['video'])
        if not v:
            continue
        row = _row(v)
        lines.append(f'| [{row["title"][:60]}]({row["url"]}) | {row["published"]} | {row["length"]} | {r["views"]:,} | '
                     f'{r["averageViewPercentage"]:.0f}% | {ytlib.clock(r["averageViewDuration"])} | {r["subscribersGained"]} |')
    lines += ['', '_Impressions and click-through rate are not in the public API: read them in Studio > Analytics > '
                  'Reach (yt-stats does this through Chrome when connected)._']
    text = '\n'.join(lines) + '\n'
    out = args.out or str(ytlib.ensure_home() / 'stats' / f'{ytlib.today()}-raw.md')
    Path(out).write_text(text)
    print(text)
    print(f'-> {out}')


def audience(args):
    start, end = _period(args.days)
    days = report(start, end, 'views,estimatedMinutesWatched', dimensions='day')
    wd = defaultdict(lambda: [0, 0, 0])
    for r in days:
        d = datetime.date.fromisoformat(r['day']).strftime('%A')
        wd[d][0] += r['views']; wd[d][1] += r['estimatedMinutesWatched']; wd[d][2] += 1
    print(f'Views by weekday, {start} to {end} (YouTube days are Pacific time):')
    order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    peak = max((wd[d][0] / max(wd[d][2], 1) for d in order), default=1) or 1
    for d in order:
        avg = wd[d][0] / max(wd[d][2], 1)
        print(f'  {d:9} {avg:9,.0f} views/day  {"#" * int(avg / peak * 30)}')
    print('\nTop countries:')
    for r in report(start, end, 'views,estimatedMinutesWatched', dimensions='country', sort='-views', max_results=8):
        print(f'  {r["country"]}  {r["views"]:,} views')
    print('\nAge and gender (% of views):')
    for r in sorted(report(start, end, 'viewerPercentage', dimensions='ageGroup,gender'), key=lambda r: -r['viewerPercentage'])[:8]:
        print(f'  {r["ageGroup"]:12} {r["gender"]:7} {r["viewerPercentage"]:.1f}%')
    print('\nHour-of-day is not in the API: yt-plan reads "When your viewers are on YouTube" in Studio via Chrome.')


def search_terms(args):
    start, end = _period(args.days)
    rows = report(start, end, 'views,estimatedMinutesWatched', dimensions='insightTrafficSourceDetail',
                  filters='insightTrafficSourceType==YT_SEARCH', sort='-views', max_results=25)
    print(f'YouTube searches that led to your videos, {start} to {end}:')
    for r in rows:
        print(f'  {r["views"]:7,} views  {r["insightTrafficSourceDetail"]}')
    if not rows:
        print('  (none yet)')


def channel_videos(args):
    h = args.channel.strip()
    if 'youtube.com/' in h:
        h = h.rstrip('/').split('/')[-1]
    q = {'id': h} if h.startswith('UC') and len(h) == 24 else {'forHandle': h if h.startswith('@') else '@' + h}
    items = get('channels', part='snippet,contentDetails,statistics', **q).get('items', [])
    if not items:
        raise ApiError(f'channel not found: {args.channel}')
    ch = items[0]
    ids = _upload_ids(ch['contentDetails']['relatedPlaylists']['uploads'], args.limit)
    rows = sorted((_row(v) for v in _videos_by_id(ids, 'snippet,contentDetails,statistics').values()),
                  key=lambda r: r['published'], reverse=True)
    subs = ch['statistics'].get('subscriberCount', '')
    lines = [f'{ch["snippet"]["title"]}\t{subs}\t{r["published"]}\t{r["days"]}\t{r["views"]}\t{r["seconds"]}\t'
             f'{r["title"].replace(chr(9), " ")}\t{r["url"]}' for r in rows]
    if args.tsv:
        new = not Path(args.tsv).exists()
        with open(args.tsv, 'a', encoding='utf-8') as f:
            if new:
                f.write('channel\tsubs\tpublished\tdays\tviews\tseconds\ttitle\turl\n')
            f.write('\n'.join(lines) + '\n')
        print(f'{ch["snippet"]["title"]}: {len(rows)} videos appended to {args.tsv}')
    else:
        print('\n'.join(lines))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd')
    sub.add_parser('doctor'); sub.add_parser('auth'); sub.add_parser('whoami')
    p = sub.add_parser('videos'); p.add_argument('--limit', type=int, default=50); p.add_argument('--json', action='store_true')
    p.add_argument('--shorts', action='store_true'); p.add_argument('--long', action='store_true')
    p = sub.add_parser('video'); p.add_argument('id')
    p = sub.add_parser('retention'); p.add_argument('id'); p.add_argument('--out')
    p = sub.add_parser('captions'); p.add_argument('id'); p.add_argument('--out'); p.add_argument('--lang', default='en')
    p = sub.add_parser('comments'); p.add_argument('--video'); p.add_argument('--days', type=int, default=14)
    p.add_argument('--unreplied', action='store_true'); p.add_argument('--out'); p.add_argument('--show', type=int, default=0)
    p = sub.add_parser('reply'); p.add_argument('--drafts', required=True); p.add_argument('--yes', action='store_true')
    p.add_argument('--pace', type=float, default=2.0)
    p = sub.add_parser('update-meta'); p.add_argument('id'); p.add_argument('--meta', required=True); p.add_argument('--yes', action='store_true')
    p = sub.add_parser('upload'); p.add_argument('file'); p.add_argument('--meta', required=True); p.add_argument('--yes', action='store_true')
    p = sub.add_parser('thumbnail'); p.add_argument('id'); p.add_argument('file'); p.add_argument('--yes', action='store_true')
    p = sub.add_parser('stats'); p.add_argument('--days', type=int, default=7); p.add_argument('--out')
    p = sub.add_parser('audience'); p.add_argument('--days', type=int, default=90)
    p = sub.add_parser('search-terms'); p.add_argument('--days', type=int, default=28)
    p = sub.add_parser('channel-videos'); p.add_argument('channel'); p.add_argument('--limit', type=int, default=30)
    p.add_argument('--tsv')
    args = ap.parse_args()
    fn = {'doctor': doctor, 'auth': auth, 'whoami': whoami, 'videos': videos, 'video': video,
          'retention': retention, 'captions': captions, 'comments': comments, 'reply': reply,
          'update-meta': update_meta, 'upload': upload, 'thumbnail': thumbnail, 'stats': stats,
          'audience': audience, 'search-terms': search_terms, 'channel-videos': channel_videos}.get(args.cmd)
    if not fn:
        ap.print_help(); return
    try:
        fn(args)
    except ApiError as e:
        sys.exit(f'error: {e}')


if __name__ == '__main__':
    main()
