#!/usr/bin/env python3
"""tts.py - free, offline voiceover with Kokoro (Apache-2.0), timed line by line for exact captions.

  tts.py lines.txt -o voice.wav [--voice af_heart] [--speed 1.05] [--gap 0.18]
      Writes voice.wav and voice.srt (one cue per line), ready for:
      shorts.py create --script lines.txt --media media/ --voice voice.wav --voice-srt voice.srt -o short.mp4
  tts.py --list                     all voice names (af_/am_ US female/male, bf_/bm_ British ...)
  tts.py --sample "text" --voices af_heart,am_michael -o samples/   one file per voice

Runs in its own environment: ~/.claude/youtube/tts/venv (made by yt-setup). This script re-launches
itself there if needed. Sends nothing anywhere.
"""
import os
import sys
from pathlib import Path

TTS = Path(os.environ.get('YT_HOME', Path.home() / '.claude' / 'youtube')) / 'tts'
PY = TTS / 'venv' / 'bin' / 'python'
if Path(sys.executable).resolve() != PY.resolve() and PY.exists() and not os.environ.get('YT_TTS_CHILD'):
    os.environ['YT_TTS_CHILD'] = '1'
    os.execv(str(PY), [str(PY)] + sys.argv)

import argparse  # noqa: E402

try:
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro
except ImportError:
    sys.exit(f'Kokoro is not installed. Set it up with /yt-setup (voice step), expected at {TTS}')

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'yt-setup'))
import ytlib  # noqa: E402


def engine():
    m, v = TTS / 'kokoro-v1.0.onnx', TTS / 'voices-v1.0.bin'
    if not m.exists() or not v.exists():
        sys.exit(f'model files missing in {TTS}')
    return Kokoro(str(m), str(v))


def trim(audio, sr, thr=0.012, pad=0.03):
    """Cut leading/trailing near-silence so our own pauses set the rhythm."""
    idx = np.where(np.abs(audio) > thr)[0]
    if not len(idx):
        return audio
    a0, a1 = max(0, idx[0] - int(pad * sr)), min(len(audio), idx[-1] + int(pad * sr))
    return audio[a0:a1]


def lang(voice):
    return 'en-gb' if voice[:1] == 'b' else 'en-us'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('lines', nargs='?'); ap.add_argument('-o', default='voice.wav')
    ap.add_argument('--voice', default=os.environ.get('YT_VOICE', 'af_heart'))
    ap.add_argument('--speed', type=float, default=1.05); ap.add_argument('--gap', type=float, default=0.18)
    ap.add_argument('--list', action='store_true'); ap.add_argument('--sample'); ap.add_argument('--voices')
    a = ap.parse_args()
    k = engine()
    if a.list:
        print(' '.join(sorted(k.get_voices()))); return
    if a.sample:
        out = Path(a.o); out.mkdir(parents=True, exist_ok=True)
        for v in (a.voices or a.voice).split(','):
            audio, sr = k.create(a.sample, voice=v, speed=a.speed, lang=lang(v))
            sf.write(out / f'{v}.wav', audio, sr); print(out / f'{v}.wav')
        return
    lines = [l.strip() for l in Path(a.lines).read_text(encoding='utf-8').splitlines() if l.strip() and not l.startswith('#')]
    # Each phrase (split at , . ? ! ;) is voiced separately so every caption cue has its exact start and end.
    # Pauses are added by us: short after commas, longer after sentences and between lines.
    import re as _re
    chunks, cues, lcues, t, sr = [], [], [], 0.0, 24000
    for line in lines:
        ls = t
        phrases = [x.strip() for x in _re.findall(r'[^,.?!;:]+[,.?!;:]*', line) if x.strip()]
        for j, ph in enumerate(phrases):
            audio, sr = k.create(ph, voice=a.voice, speed=a.speed, lang=lang(a.voice))
            audio = trim(audio, sr)
            d = len(audio) / sr
            cues.append((t, t + d, ph))
            last = j == len(phrases) - 1
            pause = a.gap + 0.12 if last else (0.10 if ph.endswith(',') else 0.22)
            chunks += [audio, np.zeros(int(pause * sr), dtype=audio.dtype)]
            t += d + pause
        lcues.append((ls, t - a.gap - 0.12, line))
    sf.write(a.o, np.concatenate(chunks), sr)
    srt = str(Path(a.o).with_suffix('.srt'))
    ytlib.write_srt(cues, srt)
    ytlib.write_srt(lcues, str(Path(a.o).with_suffix('.lines.srt')))
    print(f'{a.o}  {t:.1f}s  voice={a.voice} speed={a.speed}  captions -> {srt}')


if __name__ == '__main__':
    main()
