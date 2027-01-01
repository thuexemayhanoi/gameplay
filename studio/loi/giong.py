"""Giọng đọc tiếng Việt và kiểm lời, chạy offline. Model lấy từ GitHub Releases, không đụng Hugging Face.

Ba nguồn giọng: 'piper' (mặc định), 'tep' (thu sẵn <mã>/<số câu>.wav|flac trong tap/<mã>/giong), 'vieneu' (chỉ khi máy đã cài sẵn).
"""
import hashlib
import json
import os
import re
import subprocess
import tarfile
import unicodedata
import urllib.request
from pathlib import Path
import numpy as np

SR = 48000
KHO = Path(os.environ.get('STUDIO_MODEL', Path.home() / '.studio-model'))
GOC = 'https://github.com/k2-fsa/sherpa-onnx/releases/download/'
TAI = {'vits-piper-vi_VN-vais1000-medium': ('tts-models/', 'fa1367710767d36ed5cf13b4a449e20c35ffd12791c2e47c2e64142bfa55551a'),
       'sherpa-onnx-zipformer-vi-int8-2025-04-20': ('asr-models/', '48d0fdc9b3515eb9b00c4dfec2883207ee5ebe5c95b1959e7afce87fc3391938')}
# sắc thái: (tốc độ đọc càng nhỏ càng nhanh, nhấn nhá, nửa cung, âm lượng dB)
SAC = {'binh_thuong': (.92, .70, .8, 0), 'tap_trung': (.90, .62, .4, -.5), 'mim_cuoi': (.92, .78, 1.2, 0), 'cuoi_lon': (.86, .88, 2.0, 1), 'phan_khich': (.84, .88, 2.2, 1.5),
       'ngac_nhien': (.94, .90, 2.2, 1), 'hoang_hot': (.80, .92, 2.8, 2), 'so_hai': (.84, .88, 2.2, .5), 'ha_mieng': (.94, .90, 2.0, 1), 'cau_may': (.90, .74, .2, .5), 'kho_hieu': (.96, .84, 1.2, 0),
       'that_vong': (1.04, .66, -.6, -1), 'tiec_nuoi': (1.02, .70, -.2, -.5), 'cang_thang': (.82, .80, 1.6, 1), 'dac_y': (.94, .82, 1.0, .5), 'gian_doi': (.86, .86, 1.4, 1.5), 'hoi_hop': (.94, .74, 1.0, -1),
       'mung_thang': (.84, .92, 2.6, 2), 'bat_luc': (1.04, .68, -.4, -1), 'treu_choc': (.94, .86, 1.6, .5)}
_may, _nho = {}, {}


def tai_model(ten):
    d = KHO / ten
    if not (d / 'tokens.txt').exists():
        KHO.mkdir(parents=True, exist_ok=True)
        nhom, sha = TAI[ten]
        f = KHO / (ten + '.tar.bz2')
        if not f.exists():
            urllib.request.urlretrieve(GOC + nhom + f.name, f)
        if hashlib.sha256(f.read_bytes()).hexdigest() != sha:
            f.unlink()
            raise SystemExit(f'{ten}: tệp tải về sai mã SHA-256, đã xóa. Chạy lại.')
        with tarfile.open(f) as z:
            z.extractall(KHO, filter='data')
    return d


def _piper():
    if 'p' not in _may:
        import warnings
        warnings.filterwarnings('ignore')
        from piper_tts import PiperVoice
        _may['p'] = PiperVoice.load(tai_model('vits-piper-vi_VN-vais1000-medium') / 'vi_VN-vais1000-medium.onnx', include_alignments=True)
    return _may['p']


def _ff(x, sr, loc, ra=SR):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-', '-af', loc, '-ar', str(ra), '-f', 'f32le', '-'], input=x.astype('<f4').tobytes(), capture_output=True, check=True).stdout, '<f4')


def mo(tep, sr=SR):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(tep), '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, '<f4')


def _moc_tieng(chu, pv, tong):
    """Mốc từng tiếng từ dãy âm vị; lệch số tiếng thì chia theo độ dài chữ."""
    tu = chu.split()
    nhom, cur = [], []
    for a, b, k in pv:
        if k == ' ':
            nhom.append(cur)
            cur = []
        elif k.isalpha() or k in 'ɗɓ':
            cur.append((a, b))
    nhom = [g for g in nhom + [cur] if g]
    if len(nhom) == len(tu):
        return [[g[0][0], g[-1][1], w] for g, w in zip(nhom, tu)], True
    d = np.cumsum([0] + [len(w) + 1.5 for w in tu]) / sum(len(w) + 1.5 for w in tu)
    a, b = (nhom[0][0][0], nhom[-1][-1][1]) if nhom else (0, tong)
    return [[a + (b - a) * d[i], a + (b - a) * d[i + 1] - .02, w] for i, w in enumerate(tu)], False


def doc(chu, cam, kho_tam, lan=0, cham=1.0):
    """Đọc một câu. Trả {'x': mảng 48 kHz, 'dai', 'am_vi': [(t0,t1,âm)], 'tu': [[t0,t1,chữ]]}. Có cache theo nội dung."""
    L, N, nc, db = SAC.get(cam, SAC['binh_thuong'])
    L *= cham
    ma = hashlib.sha1(json.dumps(['piper-4', chu, L, N, nc, db, lan]).encode()).hexdigest()[:16]
    f = Path(kho_tam) / (ma + '.npz')
    if ma in _nho:
        return dict(_nho[ma])
    if f.exists():
        z = np.load(f, allow_pickle=True)
        _nho[ma] = {'x': z['x'], **json.loads(str(z['m']))}
        return dict(_nho[ma])
    from piper_tts import SynthesisConfig
    v = _piper()
    xs, pv, t = [], [], 0.
    for c in v.synthesize(chu, SynthesisConfig(length_scale=L * (1 + .012 * lan), noise_scale=max(.3, N - .07 * lan), noise_w_scale=.85), include_alignments=True):
        x = c.audio_float_array
        for a in c.phoneme_alignments or []:
            d = a.num_samples / c.sample_rate
            if pv and not (a.phoneme.isalpha() or a.phoneme == ' ') and a.phoneme not in ',.!?^$':
                pv[-1] = (pv[-1][0], t + d, pv[-1][2])       # dấu thanh, dấu nhấn: kéo dài âm đứng trước
            else:
                pv.append((t, t + d, a.phoneme))
            t += d
        xs.append(x)
    x, sr = np.concatenate(xs), c.sample_rate
    rms = np.sqrt(np.convolve(x ** 2, np.ones(441) / 441, 'same'))
    i = np.nonzero(rms > .012)[0]
    a, b = (max(0, i[0] - 500), min(len(x), i[-1] + 1600)) if len(i) else (0, len(x))
    y = _ff(x[a:b], sr, f'rubberband=pitch={2 ** (nc / 12):.5f}:formant=preserved,highpass=f=110,equalizer=f=3200:t=q:w=1.1:g=2.5,equalizer=f=260:t=q:w=1:g=-1.5,acompressor=threshold=-20dB:ratio=2.6:attack=6:release=90:makeup=3dB')
    y = y * (.16 * 10 ** (db / 20) / max(1e-4, np.sqrt((y[np.abs(y) > .01] ** 2).mean())))
    k = min(len(y), 480)
    y = y.copy()
    y[:k] *= np.linspace(0, 1, k)
    y[-k:] *= np.linspace(1, 0, k)
    pv = [(max(0, p - a / sr), q - a / sr, c_) for p, q, c_ in pv if q > a / sr]
    tu, khop = _moc_tieng(chu, pv, len(y) / SR)
    m = dict(dai=len(y) / SR, am_vi=pv, tu=tu, khop_tieng=khop)
    Path(kho_tam).mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, x=y.astype(np.float32), m=json.dumps(m, ensure_ascii=False))
    return {'x': y, **m}


def _so(s):
    s = unicodedata.normalize('NFC', s.lower())
    return re.sub(r'[^\w\s]', ' ', s).split()


def nghe(x):
    """Nhận dạng lời nói, trả chữ thường."""
    if 'r' not in _may:
        import sherpa_onnx
        d = tai_model('sherpa-onnx-zipformer-vi-int8-2025-04-20')
        _may['r'] = sherpa_onnx.OfflineRecognizer.from_transducer(encoder=str(d / 'encoder-epoch-12-avg-8.int8.onnx'), decoder=str(d / 'decoder-epoch-12-avg-8.onnx'), joiner=str(d / 'joiner-epoch-12-avg-8.int8.onnx'), tokens=str(d / 'tokens.txt'), num_threads=2)
    y = _ff(np.concatenate([np.zeros(SR // 5), x, np.zeros(SR // 4)]), SR, 'anull', 16000)
    s = _may['r'].create_stream()
    s.accept_waveform(16000, y)
    _may['r'].decode_stream(s)
    return s.result.text.lower()


def sai_lech(goc, nghe_):
    """Tỉ lệ ký tự sai (bỏ dấu thanh và dấu câu) giữa lời kịch bản và lời nghe được."""
    bo = lambda w: ''.join(c for c in unicodedata.normalize('NFD', w.replace('đ', 'd')) if not unicodedata.combining(c))
    a, b = ''.join(map(bo, _so(goc))), ''.join(map(bo, _so(nghe_)))
    d = np.arange(len(b) + 1)
    for i, x in enumerate(a, 1):
        p, d = d, np.empty(len(b) + 1, int)
        d[0] = i
        for j, y in enumerate(b, 1):
            d[j] = min(p[j] + 1, d[j - 1] + 1, p[j - 1] + (x != y))
    return float(d[-1]) / max(1, len(a))
