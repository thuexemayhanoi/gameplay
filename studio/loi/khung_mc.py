"""Khung trên (1080×688). Ba kiểu:
  anh   ảnh MC trong anh-mc/ giữ nguyên người; chỉ căn phòng phản ứng theo game: đèn kệ, quạt máy tính, gấu trên kệ
  clip  clip MC bạn tự dựng bằng công cụ khác (mc/<mã tập>.mp4)
  khoi  MC khối 3D ngồi stream
Không có bước nào sửa mặt, miệng, tay hay dáng của người trong ảnh.
"""
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image

GOC = Path(__file__).resolve().parents[2]
ANH = {p.name[:2]: p for p in sorted((GOC / 'anh-mc').glob('*.png'))}


def _mem(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def _gau(p):
    """Tách con gấu hồng trên kệ và dựng lại vách gỗ sau nó (vân gỗ chạy dọc nên lấy màu ngay phía trên)."""
    y0, y1, x0, x1 = 54, 161, 890, 958
    v = p[y0:y1, x0:x1].astype(float)
    tren = p[44:54, x0:x1].astype(float).mean(0)
    ben = (p[y0:y1, x0 - 6:x0].astype(float).mean(1) + p[y0:y1, x1:x1 + 6].astype(float).mean(1)) / 2
    nen = tren[None] * (ben / np.maximum(1, ben[:3].mean(0)))[:, None]
    d = np.abs(v - nen).max(2)
    m = _mem(22, 48, d)
    m = np.minimum(1, np.array(Image.fromarray((m * 255).astype(np.uint8)).resize((x1 - x0, y1 - y0))) / 255.)
    k = np.ones(5) / 5
    m = np.apply_along_axis(lambda c: np.convolve(c, k, 'same'), 0, np.apply_along_axis(lambda c: np.convolve(c, k, 'same'), 1, m))
    m = _mem(.25, .7, m)
    le = np.minimum(np.minimum(np.arange(x1 - x0), np.arange(x1 - x0)[::-1]) / 5, 1)
    return (y0, y1, x0, x1), v, nen * le[None, :, None] + v * (1 - le[None, :, None]), m * le


def ve_anh(bo, n, sk, muc, tep):
    """Dựng khung 'anh' ra tệp video."""
    t = np.arange(n) / 30
    p = np.asarray(Image.open(ANH[bo]).convert('RGB'))[:652]
    (y0, y1, x0, x1), gau, nen, mg = _gau(p)
    P = p.astype(np.float32).copy()
    P[y0:y1, x0:x1] = nen
    lum = P.max(2) / 255
    H, W = lum.shape
    X, Y = np.meshgrid(np.arange(W), np.arange(H))
    am = (P[..., 0] - P[..., 2]) / 255
    den = _mem(.55, .95, lum) * _mem(.05, .25, am) * ((X > 830) | ((X > 428) & (X < 515) & (Y < 150)))
    quat = _mem(.35, .8, lum) * _mem(.04, .2, (P[..., 0] - P[..., 1]) / 255) * (X < 96) * (Y < 470)
    lan = lambda m, r: np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W // r, H // r), Image.BILINEAR).resize((W, H), Image.BICUBIC), np.float32) / 255
    vung = ((X > 838) | ((X > 430) & (X < 512) & (Y < 150))).astype(np.float32)
    den2, quat2 = lan(den, 24) * vung * 1.6, lan(quat, 20) * (X < 110)
    mau = {'nguy': (255, 40, 30), 'vui': (255, 210, 70), 'buon': (70, 90, 255)}
    G = {k: np.zeros(n) for k in mau}
    nhay = np.zeros(n)
    for e in sk:
        k = {'bi_duoi': 'nguy', 'suyt': 'nguy', 'rot': 'nguy', 'ne': 'nguy', 'dich_gia': 'nguy', 'bi_danh': 'nguy', 'thang': 'vui', 'nhat': 'vui', 'bay_len': 'vui', 'thua': 'buon'}.get(e['loai'])
        u = t - e['t']
        if k:
            d = 2.4 if e['loai'] in ('bi_duoi', 'thang', 'thua') else 1.0
            G[k] = np.maximum(G[k], np.where(u > 0, np.minimum(1, u * 9) * np.exp(-np.maximum(0, u - d * .6) * 3), 0))
        if e['loai'] in ('ban_rot', 'suyt', 'thang', 'rot', 'bat_ngo', 'bi_danh'):
            for j, h in enumerate((13, 6)):
                v = (u - .12 - .34 * j) / .32
                nhay = np.maximum(nhay, np.where((v > 0) & (v < 1), h * 4 * v * (1 - v), 0))
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-s', f'{W}x{H}', '-pix_fmt', 'rgb24', '-framerate', '30', '-i', '-', '-vf', 'scale=1080:688:flags=lanczos', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-pix_fmt', 'yuv420p', str(tep)], stdin=subprocess.PIPE)
    nen8 = P.astype(np.int16)
    for f in range(n):
        o = nen8.copy()
        sang = .5 + .5 * np.sin(t[f] * 2.2)
        c = np.zeros(3, np.float32) + np.array((26, 18, 8)) * (sang - .5)
        for k, q in mau.items():
            nhip_ = .7 + .3 * np.sin(t[f] * (13 if k == 'nguy' else 7))
            c += np.array(q, np.float32) * G[k][f] * .42 * nhip_
        o[:, 430:] += (den2[:, 430:, None] * c).astype(np.int16)
        q = np.array((255, 90, 150), np.float32) * (.10 + .16 * np.sin(t[f] * 4) + .5 * muc[f] * .5) + c * .8
        o[:470, :112] += (quat2[:470, :112, None] * q).astype(np.int16)
        dy = int(round(nhay[f]))
        a, b = y0 - dy, y1 - dy
        m = mg[..., None]
        o[a:b, x0:x1] = (o[a:b, x0:x1] * (1 - m) + (gau + c * .15) * m).astype(np.int16)
        ff.stdin.write(np.clip(o, 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError('FFmpeg lỗi khi dựng khung ảnh')
