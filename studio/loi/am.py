"""Trộn tiếng: giọng, nhạc tự soạn theo chủ đề, tiếng động theo Event Timeline. Ra WAV 48 kHz, -14 LUFS, đỉnh thật dưới -1 dBTP."""
import json
import re
import subprocess
from pathlib import Path
import numpy as np

SR = 48000
KHO = Path(__file__).resolve().parents[2] / 'kho/am'
db = lambda d: 10 ** (d / 20)
tt = lambda s: np.arange(int(s * SR)) / SR
_K = {}


def kho(m, a=0, b=99, ra=.12):
    if m not in _K:
        _K[m] = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(KHO / f'{m}.ogg'), '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, '<f4').astype(float)
    y = _K[m][int(a * SR):int(b * SR)].copy()
    k = min(len(y), int(ra * SR))
    y[-k:] *= np.linspace(1, 0, k)
    return y


def _loc(x, a, b):
    """Lọc dải bằng FFT."""
    F = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    F *= 1 / (1 + (f / b) ** 4) * (f / a) ** 2 / (1 + (f / a) ** 2)
    return np.fft.irfft(F, len(x))


_r = np.random.default_rng(7)
on = lambda s: _r.normal(size=int(s * SR))
quet = lambda f: np.sin(2 * np.pi * np.cumsum(f) / SR)


def tieng(k, i=0):
    """Tiếng động: (mảng, dB). Phần tự tổng hợp và phần lấy từ kho/am."""
    if k == 'nhay':
        t = tt(.2); p = 260 + 620 * (t / .2) ** .7
        return (np.sign(quet(p)) * .05 + quet(p) * .16) * np.exp(-t * 9), -5
    if k == 'dap':
        t = tt(.14); return quet(150 * np.exp(-t * 16) + 50) * np.exp(-t * 26) * .42, -5
    if k == 'buoc':
        t = tt(.07); return quet(190 * np.exp(-t * 30) + 60) * np.exp(-t * 55) * .3 + _loc(on(.07), 800, 5000) * np.exp(-t * 90) * .05, -13
    if k == 'xu':
        t = tt(.28); f = 784 * 2 ** (min(i, 11) / 12)
        return (np.sin(2 * np.pi * f * t) * (t < .06) + np.sin(2 * np.pi * f * 1.5 * t) * (t >= .06) + .3 * np.sin(2 * np.pi * f * 3 * t)) * np.exp(-t * 13) * .22, -4
    if k == 'dam':
        t = tt(.9); return quet(85 * np.exp(-t * 5) + 32) * np.exp(-t * 5) * .8 + _loc(on(.9), 60, 500) * np.exp(-t * 9) * .5, -3
    if k == 'lan':
        t = tt(2.6); return _loc(on(2.6), 40, 210) * (.6 + .4 * np.sin(t * 19)) * np.minimum(1, t * 5) * np.minimum(1, (2.6 - t) * 2) * .55, -8
    if k == 'gam':
        t = tt(.95); f = 92 + 26 * np.sin(t * 9) - 22 * t
        return np.tanh(3 * quet(f) * (1 + .7 * np.sin(2 * np.pi * 31 * t))) * np.sin(np.pi * np.minimum(1, t / .95)) * .24 + _loc(on(.95), 200, 1400) * np.sin(np.pi * t / .95) * .08, -5
    if k == 'dien':
        t = tt(.4); return (np.sign(quet(118 + 40 * np.sign(np.sin(t * 90)))) * .1 + _loc(on(.4), 2000, 9000) * (np.sin(t * 310) > .2) * .12) * np.exp(-t * 7), -9
    if k == 'dung':
        t = tt(.6); return sum(np.sin(2 * np.pi * f * t) * (t > a) * np.exp(-np.maximum(0, t - a) * 8) for f, a in ((880, 0), (1318.5, .09))) * .16, -5
    if k == 'mo_hop':
        t = tt(.9); return sum(np.sin(2 * np.pi * 660 * 2 ** (n / 12) * t) * (t > .06 * j) * np.exp(-np.maximum(0, t - .06 * j) * 7) for j, n in enumerate((0, 4, 7, 12, 16))) * .11, -3
    if k == 'truot':
        t = tt(1.5); return _loc(on(1.5), 400, 3600) * np.sin(np.pi * t / 1.5) * .22 + quet(900 - 420 * t) * np.sin(np.pi * t / 1.5) * .04, -6
    if k == 'bat':
        t = tt(.55); return quet(170 + 330 * (1 - np.exp(-t * 6)) + 42 * np.sin(t * 62) * np.exp(-t * 4)) * np.exp(-t * 5) * .36, -3
    if k == 'lung_lay':
        t = tt(.9); return quet(420 + 130 * np.sin(t * 24)) * np.exp(-t * 2.6) * .15, -6
    if k == 'dang':
        t = tt(2.4); return quet(90 + 130 * (t / 2.4) ** 2) * np.minimum(1, t * 3) * np.minimum(1, (2.4 - t) * 3) * .16 + _loc(on(2.4), 90, 500) * (t / 2.4) * .22, -5
    if k == 'xep':
        t = tt(.3); return _loc(on(.3), 250, 2400) * np.exp(-t * 18) * .5 + quet(120 * np.exp(-t * 9) + 50) * np.exp(-t * 14) * .4, -4
    if k == 'rot_nho':
        t = tt(.2); return quet(210 * np.exp(-t * 18) + 60) * np.exp(-t * 20) * .34, -9
    if k == 'coi':
        t = tt(.42); return (np.sign(quet(0 * t + 587)) * .05 + quet(0 * t + 587) * .12 + quet(0 * t + 880) * .09) * np.minimum(1, t * 60) * np.exp(-np.maximum(0, t - .26) * 26), -5
    if k == 'phim':
        t = tt(.035); return on(.035) * np.exp(-t * 190) * .12 + np.sin(2 * np.pi * (1900 + 90 * (i % 5)) * t) * np.exp(-t * 230) * .06, -9
    return {'vut': lambda: (kho('AT138'), -9), 'a': lambda: (kho('AT035', .2, 1.3, .8), -6), 'va': lambda: (kho('AT163'), -6), 'bop': lambda: (kho('AT163'), -2), 'vui': lambda: (kho('AT037', 0, 2.2, .8), -10),
            'phao': lambda: (kho('AT143', 0, 1.5, .4), -12), 'cua_sap': lambda: (kho('AT044', 0, .9, .3), -4), 'thua': lambda: (kho('AT166'), -7), 'gach': lambda: (kho('AT066', 0, .5), -15), 'hoi_sinh': lambda: (kho('AT143', 0, 1.2, .4), -12)}[k]()


NHAC = [  # bpm, gốc (nốt MIDI), vòng hợp âm (bậc nửa cung, 1 là trưởng), kiểu tiếng, mật độ trống
    (150, 57, ((0, 0), (8, 1), (3, 1), (10, 1)), 'vuong', 1.0), (126, 60, ((0, 1), (7, 1), (9, 0), (5, 1)), 'chuong', .6), (140, 60, ((0, 1), (9, 0), (5, 1), (7, 1)), 'vuong', .9),
    (122, 57, ((0, 0), (5, 0), (10, 1), (7, 0)), 'gay', .7), (118, 52, ((0, 0), (8, 1), (5, 0), (7, 1)), 'mem', .8), (132, 57, ((0, 0), (5, 0), (7, 1), (0, 0)), 'chuong', .7)]


def nhac(kieu, giay, seed, cang):
    """Nhạc nền tự soạn, lặp bốn ô nhịp, có biến tấu theo hạt giống. cang: [(a, b)] đoạn bị đuổi, trống dày lên."""
    bpm, goc, vong, tieng_, trong = NHAC[kieu]
    r = np.random.default_rng(seed)
    goc += int(r.integers(-2, 3))
    n = int(giay * SR)
    B, o = np.zeros(n + SR * 2), 60 / bpm / 2
    def them(x, t, g):
        i = int(t * SR)
        if i < n:
            B[i:i + len(x)] += x[:len(B) - i] * g
    def not_(m, d, k):
        t = tt(d); f = 440 * 2 ** ((m - 69) / 12); p = 2 * np.pi * f * t
        if k == 'vuong':
            return (np.sign(np.sin(p) - .3) * .35 + np.sin(p) * .5) * np.exp(-t * 7)
        if k == 'chuong':
            return (np.sin(p) + .4 * np.sin(2.76 * p) * np.exp(-t * 9) + .2 * np.sin(5.4 * p) * np.exp(-t * 16)) * np.exp(-t * 5) * .7
        if k == 'gay':
            return sum(np.sin(p * h) / h * np.exp(-t * (4 + 3 * h)) for h in (1, 2, 3, 4, 5)) * .8
        return (np.sin(p) + .5 * np.sin(p * 1.005) + .25 * np.sin(2 * p)) * np.exp(-t * 3) * np.minimum(1, t * 40) * .6
    mau_ = [r.choice([0, 1, 2, 1, 3], 8) for _ in range(2)]
    nghi = [r.random(8) < .28 for _ in range(2)]
    trongt = tt(.11); kick = quet(150 * np.exp(-trongt * 30) + 48) * np.exp(-trongt * 22)
    hat = _loc(on(.045), 6000, 14000) * np.exp(-tt(.045) * 110)
    sn = _loc(on(.13), 900, 7000) * np.exp(-tt(.13) * 30) * .6 + quet(0 * tt(.13) + 190) * np.exp(-tt(.13) * 30) * .4
    t, k = 0., 0
    while t < giay:
        bac, tr = vong[(k // 8) % 4]
        hop = [0, 4 if tr else 3, 7, 12]
        q = (k // 32) % 2
        cg = any(a <= t < b for a, b in cang)
        j = k % 8
        if not nghi[q][j] or cg:
            them(not_(goc + 12 + bac + hop[mau_[q][j]] + (12 if kieu in (1, 5) else 0), .42, tieng_), t, .10)
        if j in (0, 3, 4, 6) or cg:
            b = tt(.24); f = 440 * 2 ** ((goc - 12 + bac + (7 if j == 6 else 0) - 69) / 12)
            them(np.tanh(2 * np.sin(2 * np.pi * f * b)) * np.exp(-b * 8), t, .15)
        if j in (0, 4) or (cg and j % 2 == 0):
            them(kick, t, .32 * trong)
        if j in (2, 6):
            them(sn, t, .15 * trong)
        if j % 2 or cg:
            them(hat, t, .10 * trong)
        t += o
        k += 1
    return B[:n]


def tron(m, n, cau, phu, tep, seed, sua_db=0.):
    """m: Man; cau: câu thoại; phu: số liệu từ canh_game.dung. Trả mức giọng theo khung (0..1) và số đo trước khi chuẩn hóa."""
    L = int(n / 30 * SR)
    giong, hieu = np.zeros(L), np.zeros(L)
    cang = [(a, b) for a, b, k in m.the if k == 'so']
    nen = nhac(m.cd['nhac'], L / SR, seed, cang)
    def dat(b, x, t, g=0.):
        i = int(max(0, t) * SR)
        k = min(len(x), L - i)
        if k > 0:
            b[i:i + k] += x[:k] * db(g)
    for c in cau:
        dat(giong, c['x'], c['t'])
    for i, (t, k) in enumerate(sorted(m.am)):
        x, g = tieng(k, i)
        dat(hieu, x, t, g)
    for i, (t, _) in enumerate(sorted(m.xu, key=lambda q: q[0])):
        x, g = tieng('xu', i % 12)
        dat(hieu, x, t, g)
    for t in phu['buoc']:
        x, g = tieng('buoc')
        dat(hieu, x, t, g)
    for i, (t, _, _) in enumerate(m.phim):
        x, g = tieng('phim', i)
        dat(hieu, x, t, g)
    w = np.ones(L)
    for a, b in m.im:                                 # nhạc tắt phụt khi lộ bẫy, chờ tới lúc hồi sinh
        i, j = int(a * SR), min(L, int(b * SR))
        w[i:j] = 0
        w[j:j + 9000] = np.linspace(0, 1, 9000)[:max(0, L - j)]
    w[-14000:] *= np.linspace(1, 0, 14000)
    F = SR // 30
    muc = np.array([np.sqrt((giong[i * F:(i + 1) * F] ** 2).mean()) if (i + 1) * F <= L else 0 for i in range(n)])
    muc = np.clip(muc / max(1e-4, np.quantile(muc[muc > .01], .92)), 0, 1)
    e = np.repeat((muc > .05).astype(float), F)[:L]
    e = np.pad(e, (0, L - len(e)))
    k = int(.14 * SR)
    c = np.cumsum(np.pad(e, (k, k)))
    mu = (c[2 * k:] - c[:-2 * k])[:L] / (2 * k)
    mu = np.clip(np.pad(mu, (0, L - len(mu))) * 1.6, 0, 1)
    tr = giong * db(3.5 + sua_db) + nen * w * db(-9.5) * (1 - .58 * mu) + hieu * db(-1) * (1 - .38 * mu)
    tr = np.tanh(tr / .92) * .92
    tep = Path(tep)
    tho = tep.with_suffix('.tho.wav')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f64le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'pan=stereo|c0=c0|c1=c0', '-c:a', 'pcm_f32le', str(tho)], input=tr.tobytes(), check=True)
    q = do_am(tho)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(tho), '-af', f"loudnorm=I=-14:TP=-1.8:LRA=11:measured_I={q['input_i']}:measured_TP={q['input_tp']}:measured_LRA={q['input_lra']}:measured_thresh={q['input_thresh']}:offset={q['target_offset']},alimiter=limit=0.80:level=0", '-ar', str(SR), str(tep)], check=True)
    tho.unlink()
    return muc


def do_am(tep):
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(tep), '-vn', '-af', 'loudnorm=I=-14:TP=-1.8:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return json.loads(re.findall(r'\{[^{}]+\}', p)[-1])
