#!/usr/bin/env python3
"""Vietnamese voice and mouth shapes. Each written word is one syllable, so onset, vowel and ending give the shapes directly."""
import argparse, json, re, subprocess, sys, unicodedata
from pathlib import Path
import numpy as np
from common import CACHE, Fail
def read_wav(f, sr=16000):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, stdin=subprocess.DEVNULL)
    if r.returncode: raise Fail(f'Không đọc được âm thanh {f}')
    return np.frombuffer(r.stdout, np.float32), sr
ONSET = {'m': 'M', 'b': 'M', 'p': 'M', 'ph': 'F', 'v': 'F', 'th': 'T', 't': 'T', 'đ': 'T', 'n': 'T', 'l': 'T', 'nh': 'N', 's': 'S', 'x': 'S', 'r': 'S', 'tr': 'S', 'ch': 'S', 'd': 'S', 'gi': 'S', 'kh': 'K', 'k': 'K', 'c': 'K', 'g': 'K', 'gh': 'K', 'ng': 'K', 'ngh': 'K', 'h': 'K', 'qu': 'U'}
#            open  round wide press tongue
SHAPE = {'M': (0, .05, 0, 1, 0), 'F': (.10, .1, .05, .35, 0), 'T': (.20, .05, .1, 0, .9), 'N': (.16, 0, .2, 0, .6), 'S': (.14, .12, .2, 0, .2), 'K': (.26, .05, .05, 0, 0), 'U': (.20, .95, -.3, 0, 0),
 'a': (.86, 0, .10, 0, .1), 'ă': (.80, 0, .05, 0, .1), 'â': (.52, .05, 0, 0, .1), 'e': (.58, 0, .35, 0, .3), 'ê': (.42, 0, .42, 0, .3), 'i': (.22, 0, .60, 0, .4), 'y': (.22, 0, .60, 0, .4), 'o': (.68, .55, -.15, 0, 0), 'ô': (.50, .85, -.25, 0, 0), 'ơ': (.50, .15, 0, 0, .1), 'u': (.26, 1., -.35, 0, 0), 'ư': (.26, .05, .25, 0, .1)}
END = {'m': 'M', 'p': 'M', 'n': 'T', 't': 'T', 'nh': 'N', 'ch': 'N', 'ng': 'K', 'c': 'K'}
def syllable(w):
    w = re.sub(r'[^a-zàáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]', '', unicodedata.normalize('NFC', w.lower())); plain = ''.join(c for c in unicodedata.normalize('NFD', w) if unicodedata.category(c) != 'Mn' or c in '\u0302\u0306\u031b'); plain = unicodedata.normalize('NFC', plain)
    on = next((o for o in ('ngh', 'ng', 'nh', 'ph', 'th', 'tr', 'ch', 'kh', 'gh', 'gi', 'qu', 'm', 'b', 'p', 'v', 't', 'đ', 'n', 'l', 's', 'x', 'r', 'd', 'k', 'c', 'g', 'h') if plain.startswith(o)), ''); rest = plain[len(on):]
    if on == 'gi' and not rest: rest = 'i'
    en = next((e for e in ('ng', 'nh', 'ch', 'm', 'p', 'n', 't', 'c') if rest.endswith(e) and len(rest) > len(e)), ''); v = rest[:len(rest)-len(en)] if en else rest
    return ONSET.get(on), [c for c in v if c in SHAPE] or ['ơ'], END.get(en)
def envelope(a, sr, hop=.01):
    n = int(sr*hop); w = int(sr*.025); return np.array([np.sqrt((a[i:i+w]**2).mean()) for i in range(0, max(1, len(a)-w), n)])
def align(a, sr, words):
    """Place syllables on the loud stretches by dynamic programming: cuts like quiet frames and natural lengths."""
    e = envelope(a, sr); e = np.convolve(e, np.ones(3)/3, 'same'); th = max(.012, e.max()*.07); on = np.nonzero(e > th)[0]
    if len(on) < 5: raise Fail('File lời thoại gần như im lặng')
    s, t = on[0], on[-1]+1; x = e[s:t]/e.max(); N, K = len(x), len(words); wt = np.array([1+.28*(len(syllable(w)[1])-1)+(.14 if syllable(w)[2] else 0)+(.18 if re.search(r'[,.?!]$', w) else 0) for w in words]); mu = wt/wt.sum()*N; cost = np.full((K+1, N+1), 1e9); cost[0, 0] = 0; back = np.zeros((K+1, N+1), int); q = np.append(x, 0)
    for k in range(1, K+1):
        lo, hi = max(4, int(mu[k-1]*.45)), int(mu[k-1]*2.0)+2
        for j in range(k*4, N+1):
            i0, i1 = max(0, j-hi), j-lo
            if i1 < i0: continue
            i = np.arange(i0, i1+1); c = cost[k-1, i]+((j-i-mu[k-1])/(mu[k-1]*.42))**2+(2.6*q[j] if k < K else 0); b = int(c.argmin()); cost[k, j] = c[b]; back[k, j] = i0+b
    j = N; cut = [N]
    for k in range(K, 0, -1): j = back[k, j]; cut.append(j)
    cut = [(s+c)*.01 for c in cut[::-1]]; return [[round(cut[i], 3), round(cut[i+1], 3)] for i in range(K)]
def mouth_keys(a, sr, text, start, times=None):
    """Mouth channels for one line. Without text the jaw follows loudness only."""
    e = envelope(a, sr); pk = np.percentile(e, 96)+1e-6; lvl = lambda t0, t1: float(np.clip(e[max(0, int(t0*100)):max(1, int(t1*100))+1].mean()/pk, 0, 1)) if len(e) else 0
    keys = {c: [[start-.05, 0., ]] for c in ('open', 'round', 'wide_mouth', 'press_lips', 'tongue')}
    def put(t, sh, k=1.):
        for c, v in zip(('open', 'round', 'wide_mouth', 'press_lips', 'tongue'), sh): keys[c].append([start+t, round(v*k if c == 'open' else v, 3)])
    words = text.split() if text else []; out = []
    if not words:
        for i in range(0, len(e), 7): put(i*.01, (float(np.clip(e[i]/pk, 0, 1))*.75, .1, .1, 0, 0))
        return dict(keys=keys, words=[], seconds=len(a)/sr)
    times = times or align(a, sr, words); best = sorted(range(len(words)), key=lambda i: -lvl(*times[i])*(times[i][1]-times[i][0]))[:max(1, len(words)//3)]
    for i, (w, (t0, t1)) in enumerate(zip(words, times)):
        on, vs, en = syllable(w); n = t1-t0; k = .62+.45*lvl(t0, t1); t = t0
        if on: put(t0+min(.03, n*.15), SHAPE[on]); t = t0+min(.10, n*.32)
        vend = t1-(min(.07, n*.24) if en else n*.12); m = len(vs)
        for j, v in enumerate(vs): put(t+(vend-t)*((j+.35)/m), SHAPE[v], k)
        if en: put(t1-.015, SHAPE[en])
        gap = (times[i+1][0]-t1) if i+1 < len(times) else 1
        if gap > .09: put(t1+.06, (.02, 0, 0, .1, 0))
        out.append([round(start+t0, 3), round(start+t1, 3), w, i in best])
    put(len(a)/sr+.06, (0, 0, 0, 0, 0))
    for c, L in keys.items(): L.sort(); L[:] = [q for i, q in enumerate(L) if i == 0 or q[0]-L[i-1][0] > .012]
    return dict(keys=keys, words=out, seconds=len(a)/sr)
def tts(text, out, voice=3, speed=1.1, stretch=1.):
    """Offline voice: Supertonic 3 through sherpa-onnx. Optional, installed with install.sh --voice."""
    d = CACHE/'voice'
    if not (d/'vocoder.int8.onnx').exists(): raise Fail('Chưa cài giọng đọc. Chạy: bash install.sh --voice, hoặc đưa file giọng bằng --audio')
    import sherpa_onnx as so
    m = so.OfflineTtsSupertonicModelConfig(duration_predictor=str(d/'duration_predictor.int8.onnx'), text_encoder=str(d/'text_encoder.int8.onnx'), vector_estimator=str(d/'vector_estimator.int8.onnx'), vocoder=str(d/'vocoder.int8.onnx'), tts_json=str(d/'tts.json'), unicode_indexer=str(d/'unicode_indexer.bin'), voice_style=str(d/'voice.bin'))
    t = so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(supertonic=m, num_threads=2))); g = so.GenerationConfig(); g.sid = voice; g.num_steps = 16; g.speed = speed; g.extra = {'lang': 'vi'}; r = t.generate(text, g); x = np.array(r.samples, np.float32); e = np.abs(x) > .012; i = np.nonzero(e)[0]; x = x[max(0, i[0]-int(.03*r.sample_rate)):i[-1]+int(.06*r.sample_rate)]
    p = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(r.sample_rate), '-ac', '1', '-i', '-', '-af', f'atempo={stretch},highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=7', '-ar', '48000', str(out)], input=x.tobytes(), capture_output=True)
    if p.returncode: raise Fail(p.stderr.decode()[-300:])
    return Path(out)
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('text'); p.add_argument('out'); p.add_argument('--voice', type=int, default=3); p.add_argument('--speed', type=float, default=1.1); p.add_argument('--stretch', type=float, default=1.); a = p.parse_args()
    try: print(tts(a.text, a.out, a.voice, a.speed, a.stretch))
    except Fail as e: print('LỖI:', e, file=sys.stderr); sys.exit(2)
