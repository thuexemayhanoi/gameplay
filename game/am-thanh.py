"""Trộn giọng, nhạc 8 bit và tiếng động theo mốc của màn game, ra -14 LUFS; ghi thêm muc.json (độ lớn giọng từng khung).
  python3 game/am-thanh.py <tập> <ra.wav>      cần numpy, ffmpeg. Nhạc và tiếng ở kho/am, giọng ở tap/<tập>/giong."""
import json, subprocess, sys, re
from pathlib import Path
import numpy as np
G = Path(__file__).resolve().parent.parent; T = str(G / 'tap' / sys.argv[1]); RA = sys.argv[2]; SR = 48000; M = json.load(open(T + '/moc.json')); L = json.load(open(T + '/loi-moc.json')); C = json.load(open(T + '/cu-dong.json'))
n = int(M['giay'] * SR); hieu = np.zeros((n, 2)); nhac = np.zeros((n, 2)); giong = np.zeros((n, 2)); db = lambda d: 10 ** (d / 20)
def mo(f): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ar', str(SR), '-ac', '2', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(float)
K = {}; kho = lambda m: K.setdefault(m, mo(f'{G}/kho/am/{m}.ogg'))
def dat(b, x, t, d=0., lech=0.):
    i = int(t * SR); x = x if x.ndim == 2 else np.stack([x * min(1, 1 - lech), x * min(1, 1 + lech)], 1); m = min(len(x), n - i)
    if m > 0: b[i:i + m] += x[:m] * db(d)
def cat(x, a, b, ra=.12): y = x[int(a * SR):int(b * SR)].copy(); k = min(len(y), int(ra * SR)); y[-k:] *= np.linspace(1, 0, k)[:, None]; return y
tt = lambda s: np.arange(int(s * SR)) / SR
def xu(k): # tiếng nhặt xu tự chế: hai nốt sáng, lên dần theo số xu
    t = tt(.28); f = 784 * 2 ** (min(k, 9) / 12); a = np.sin(2 * np.pi * f * t) * (t < .06) + np.sin(2 * np.pi * f * 1.5 * t) * (t >= .06) + .3 * np.sin(2 * np.pi * f * 3 * t); return a * np.exp(-t * 13) * .22
def nhay(): t = tt(.20); p = 2 * np.pi * np.cumsum(260 + 620 * (t / .2) ** .7) / SR; return np.sign(np.sin(p)) * .05 * np.exp(-t * 9) + np.sin(p) * .16 * np.exp(-t * 9)
def dap(): t = tt(.14); return np.sin(2 * np.pi * np.cumsum(150 * np.exp(-t * 16) + 50) / SR) * np.exp(-t * 26) * .42
def phim(s=1): t = tt(.035); r = np.random.default_rng(s); return r.normal(size=len(t)) * np.exp(-t * 190) * .12 + np.sin(2 * np.pi * 2100 * t) * np.exp(-t * 230) * .06
# nhạc: lặp, tắt phụt lúc sập đích (19,3 s), trở lại lúc hồi sinh
x = kho('AT194'); i = 0
while i < n: m = min(len(x), n - i); nhac[i:i + m] += x[:m]; i += len(x)
g = np.ones(n); a, b = int(19.28 * SR), int(M['lai'] * SR); g[a:b] = 0; g[a - 1400:a] = np.linspace(1, 0, 1400); g[b:b + 9000] = np.linspace(0, 1, 9000); g[-12000:] *= np.linspace(1, 0, 12000); nhac *= g[:, None] * db(-7)
for k, t in enumerate(M['xu']): dat(hieu, xu(k), t, -3)
for t in M['nhay']: dat(hieu, nhay(), t, -5)
for t in M['dap']: dat(hieu, dap(), t, -2)
for a_, b_ in [(1.78, 3.05), (7.25, 8.1), (11.4, 13.45), (14.6, 16.95)]:
    for t in np.arange(a_, b_, np.pi / 11 / 1.15): dat(hieu, dap(), t, -15)
for t in M['gach']: dat(hieu, cat(kho('AT066'), 0, .5), t, -15)
dat(hieu, cat(kho('AT138'), 0, .76), M['biRoi'] - .75, -8); dat(hieu, cat(kho('AT035'), .2, 1.2, .8), M['biRoi'], -6)
dat(hieu, kho('AT163'), M['hatTeo'], -5); dat(hieu, kho('AT138'), M['hatTeo'] + .05, -9); dat(hieu, kho('AT138'), 11.0, -10)
dat(hieu, cat(kho('AT037'), 0, 2.2, .8), 17.72, -10); dat(hieu, cat(kho('AT143'), 0, 1.5, .4), 17.8, -14)
dat(hieu, cat(kho('AT044'), 0, .9, .3), M['sap'], -4); dat(hieu, kho('AT144'), M['sap'] + .12, -11); dat(hieu, kho('AT138'), 19.75, -6)
dat(hieu, cat(kho('AT035'), .2, 1.4, .9), M['roi'], -2); dat(hieu, dap(), M['roi'], 3); dat(hieu, kho('AT166'), 20.72, -6); dat(hieu, cat(kho('AT143'), 0, 2.0, .6), 21.55, -15)
for i, (t, k) in enumerate(C['events']):
    if k in ('key', 'key2', 'click'): dat(hieu, phim(i), t, -7, -.15 if k == 'click' else .1)
for l in L: dat(giong, mo(f"{T}/giong/{l['id']}.flac"), l['a'], 4.0)
F = SR // 30; muc = np.array([np.sqrt((giong[i * F:(i + 1) * F] ** 2).mean()) for i in range(n // F)]); json.dump([round(float(v), 2) for v in np.clip(muc / np.quantile(muc[muc > .01], .92), 0, 1)], open(T + '/muc.json', 'w'))
# nhạc và tiếng động nép xuống khi có lời
e = np.abs(giong).max(1); w = int(.03 * SR); e = np.convolve(e, np.ones(w) / w, 'same'); mu = (e > .015).astype(float); w = int(.16 * SR); mu = np.convolve(mu, np.ones(w) / w, 'same')
tr = giong + nhac * (1 - .55 * mu)[:, None] + hieu * (1 - .35 * mu)[:, None]; tr = np.tanh(tr / .95) * .95; THO = RA + '.tho.wav'; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', THO], input=tr.astype(np.float64).tobytes(), check=True)
p = subprocess.run(['ffmpeg', '-hide_banner', '-i', THO, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr; q = json.loads(re.findall(r'\{[^{}]+\}', p)[-1])
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', THO, '-af', f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={q['input_i']}:measured_TP={q['input_tp']}:measured_LRA={q['input_lra']}:measured_thresh={q['input_thresh']}:offset={q['target_offset']},alimiter=limit=0.84:level=0", '-ar', str(SR), RA], check=True)
Path(THO).unlink()
print('xong', RA, 'tho', q['input_i'], 'LUFS')
