"""Bộ màn chơi: 22 mô-đun thử thách ghép nối tiếp theo kịch bản.

Mỗi mô-đun nhận ba mốc: ts (vào), te (chuyện xảy ra), tk (ra), tự đặt sàn, chướng ngại, đường chạy, máy quay, và
ghi Event Timeline. Thời lượng do lời thoại quyết định nên hình luôn khớp giọng.
"""
import numpy as np
from .khoi import *
from . import chu_de as cd

FPS = 30
VT = 5.0                                             # tốc độ chạy, mét/giây
TOI_THIEU = {}                                       # tên -> (giây tối thiểu trước, sau sự kiện)


def moc(truoc, sau):
    def f(h):
        TOI_THIEU[h.__name__] = (truoc, sau)
        return h
    return f


class Man:
    def __init__(s, chu_de, seed):
        s.cd = cd.CHU_DE[chu_de]
        s.r = np.random.default_rng(seed)
        s.t = 0.
        s.p = np.zeros(3)
        s.khoa = [[0, 0, 0, 0, 'dung']]
        s.the, s.sk, s.phim, s.may, s.chu, s.xu = [], [], [], [], [], []
        s.loai_ra, s.rung, s.loe, s.hat, s.dong, s.tinh = [], [], [], [], [], []
        s.hep, s.bang_chu, s.im, s.am, s.nghi, s.lui, s.nang, s.bam = [], [], [], [], [], [], [], []
        s.im_lang = 0
        s._mau = int(s.r.integers(6))

    # ---- ghi chép ----
    def skien(s, t, loai, **k):
        s.sk.append(dict(t=round(float(t), 3), loai=loai, **k))

    def toi(s, t, x=None, y=None, z=None, k='chay', **o):
        q = s.khoa[-1]
        if t <= q[0] + 1e-3:
            t = q[0] + 1e-3
        s.khoa.append([t, q[1] if x is None else x, q[2] if y is None else y, q[3] if z is None else z, k, o])
        s.p = np.array(s.khoa[-1][1:4], float)
        if k == 'nhay' and not o.get('im'):
            s.phim.append((q[0] - .07, 'SPACE', .16))
            s.skien(q[0], 'nhay')
            s.am.append((q[0], 'nhay'))
            s.am.append((t, 'dap'))
            s.hat.append((t, 'bui', s.p.copy()))
            s.skien(t, 'dap')
        if k in ('chay', 'nhay') and x is not None and abs(x - q[1]) > .25:
            s.phim.append((q[0] - .05, 'D' if x < q[1] else 'A', min(.35, t - q[0])))
        return s

    def cam(s, t, kieu, **o):
        s.may.append((float(t), kieu, o))

    def nhan(s, t, chu, mau_='#ff3b57', d=.85):
        s.chu.append((float(t), float(t + d), chu, mau_))

    def chan(s, t, m=.5):
        s.rung.append((float(t), m))

    # ---- dựng ----
    def mau_san(s):
        s._mau = (s._mau + 1) % 6
        return s.cd['san'][s._mau]

    def san(s, z0, z1, x=0., w=1.7, y=None, m=None, o=1.1):
        y = s.p[1] if y is None else y
        if z1 - z0 < .05:
            return
        s._lop = (getattr(s, '_lop', 0) + 1) % 5          # lệch vài mili mét để hai sàn chồng mép không nhấp nháy
        s.tinh.append(khoi(HOP, (x, y - .28 - .004 * s._lop, (z0 + z1) / 2), (w, .28, (z1 - z0) / 2), m or s.mau_san(), SAN, .07, ex=(o, 0)))

    def duong(s, z0, z1, w=1.7, y=None):
        """Sàn liền, chia đoạn 5-8 m cho đổi màu."""
        z = z0
        while z1 - z > .05:
            d = float(s.r.uniform(5, 8))
            if z1 - z - d < 2:
                d = z1 - z
            s.san(z, z + d, w=w, y=y)
            z += d

    def chay_toi(s, t, x=0., w=1.7):
        """Chạy đều tới thời điểm t, lót sàn tới đó, trả z."""
        q = s.khoa[-1]
        z = q[3] + VT * (t - q[0])
        s.duong(q[3], z, w)
        s.toi(t, x, None, z)
        return z

    def vat(s, a, b, f):
        """Vật động trong khoảng a..b; f(t) -> (len(t), q, 23)."""
        s.dong.append((a, b, f))

    def bo(s, ai, t, v=(3, 6, 2), ly='roi'):
        """Bạn chơi bị loại lúc t, văng theo vận tốc v, tới mô-đun sau mới trở lại."""
        s.loai_ra.append([ai, float(t), np.array(v, float), None])
        s.skien(t + .05, 'ban_rot', ai=ai)
        s.nhan(t + .12, {'bi': 'BI RỚT!', 'teo': 'TÈO RỚT!'}[ai], '#ff8a1e')
        s.am.append((t, 'va'))
        s.am.append((t + .15, 'a'))

    def hoi_sinh(s, t, xa=7.):
        """Xuất hiện lại ở điểm lưu phía trước."""
        z = max(q[3] for q in s.khoa) + xa
        y = s._y0
        s.khoa.append([t, 0, y, z, 'hut', {}])
        s.p = np.array([0, y, z])
        s.san(z - 2.2, z + 1.5, y=y, w=1.9)
        s.tinh += [khoi(TRU, (0, y + .01, z), (1.05, .03, 1.05), '#2fae8c', NHUA), khoi(XUYEN, (0, y + .03, z), (1.12, .22, 1.12), '#7affd0', SANG, ex=(.25, 0))]
        s.loe.append((t, .9, .25))
        s.hat.append((t, 'khoi', s.p.copy()))
        s.am.append((t, 'hoi_sinh'))
        s.cam(t, 'can')
        return z + 1.5

    def cong(s, z, chu, nen, y=None, m='#ff4d5a'):
        y = s.p[1] if y is None else y
        s.tinh += [khoi(TRU, (2.05 * q, y + 1.7, z), (.15, 1.9, .15), m, SOC, ex=(2.5, 1)) for q in (1, -1)]
        s.bang_chu.append((chu, nen, (0, y + 3.55, z), (2.3, .55, .10)))

    def so(s, a, b):
        s.the.append((a, b, 'so'))


def nhip(s, ts, te, truoc='truoc', sau='sau'):
    """Nửa đầu quay mặt nhân vật đang nói, rồi cắt ra sau lưng để thấy chướng ngại."""
    q = te - max(1.15, min(1.9, (te - ts) * .5))
    if q - ts > .8:
        s.cam(ts, truoc if s.r.random() < .7 else 'ngang')
        s.cam(q, sau)
    else:
        s.cam(ts, sau)


# ================= các mô-đun =================
@moc(1.0, .9)
def bd(s, ts, te, tk, a):
    s.san(-3, 3.2, w=2.6, y=0)
    s.cong(2.6, 'XUẤT PHÁT', '#3f7bff', 0, '#3f7bff')
    s.cam(0, 'chao')
    s.the.append((ts, te - .1, 'vay'))
    s.toi(te, 0, 0, 0, 'dung')
    s.skien(te, 'bat_dau')
    s.nhan(te, 'CHẠY THÔI!', '#ff3b57')
    s.am.append((te, 'coi'))
    s.cam(te - .05, 'sau')
    s.duong(3.2, VT * (tk - te))
    s.toi(tk, 0, 0, VT * (tk - te))


@moc(1.6, 2.2)
def nhay(s, ts, te, tk, a):
    n = int(a or 3)
    nhip(s, ts, te)
    z = s.chay_toi(te)
    t, x, y = te, 0, s.p[1]
    s.am_dau = te
    for i in range(n):
        nx = float(s.r.uniform(.3, .8)) * (1 if i % 2 else -1) if i < n - 1 else 0
        ny, nz = y + .28, z + 2.7
        cuoi = i == n - 1
        if not cuoi:
            s.san(nz - .75, nz + .95, nx, .95, ny)
        s.toi(t + .58, nx, ny, nz, 'nhay', h=1.0)
        s.xu.append((t + .30, ((x + nx) / 2, y + 1.9, z + 1.35)))
        t, x, y, z = t + .58, nx, ny, nz
        if not cuoi:
            s.toi(t + .16, nx, ny, nz + .7)
            t, z = t + .16, nz + .7
    s.hep.append((te - .5, t + .1, .25))
    if tk - t > .9:
        s.cam(t + .15, 'can' if s.r.random() < .5 else 'truoc')
    s.san(z - .8, z + .4, y=y)
    s.duong(z + .4, z + VT * max(.1, tk - t), y=y)
    s.toi(max(tk, t + .1), 0, y, z + VT * max(.1, tk - t))


@moc(1.9, 1.6)
def thanh(s, ts, te, tk, a):
    nhip(s, ts, te)
    z = s.chay_toi(te - .30)
    y = s.p[1]
    zc = z + 3.0
    s.tinh.append(khoi(TRU, (0, y - .29, zc), (3.5, .28, 3.5), s.mau_san(), SAN, ex=(1.1, 0)))
    s.tinh += [khoi(TRU, (0, y + .35, zc), (.34, .42, .34), '#2f2b3a'), khoi(CAU, (0, y + .95, zc), (.34,) * 3, '#ff4f8a')]
    m, w = s.cd['san'][0], 2.3 * (1 if s.r.random() < .5 else -1)
    def f(t):
        g = w * (t - te)
        R = quay(0, g + np.pi / 2, 0)
        k = np.stack([khoi(HOP, (0, 0, 0), (3.2, .15, .15), '#ff3d4f', SOC, .12, ex=(3, 0)), khoi(CAU, (3.25, 0, 0), (.30,) * 3, '#ffd23e'), khoi(CAU, (-3.25, 0, 0), (.30,) * 3, '#ffd23e')])
        return dat_nhom(k, np.tile([0, y + .42, zc], (len(t), 1)), R)
    s.vat(ts, tk + 2, f)
    s.toi(te + .34, .0, y, zc - .9, 'nhay', h=1.15)
    s.skien(te, 'ne')
    s.am.append((te, 'vut'))
    s.nhan(te + .08, str(s.r.choice(['NÉ ĐẸP!', 'HÚ HỒN!', 'QUA RỒI!'])), '#25b864')
    s.toi(te + .55, .95, y, zc + .1)
    s.toi(te + .85, .3, y, zc + 2.0)
    if a:
        s.bo(a, te - .12, (4.5 * np.sign(w), 6.5, 3))
        s.chan(te - .1, .6)
    t = te + 1.05
    s.toi(t, 0, y, zc + 3.3)
    s.cam(te + .75, 'can' if tk - te > 2.1 else 'truoc')
    s.duong(zc + 3.3, zc + 3.3 + VT * max(.1, tk - t), y=y)
    s.toi(max(tk, t + .1), 0, y, zc + 3.3 + VT * max(.1, tk - t))


@moc(1.5, 2.4)
def gach(s, ts, te, tk, a):
    nhip(s, ts, te, 'ngang')
    z = s.chay_toi(te)
    y, D, v = s.p[1], max(1.9, min(3.2, tk - te - .7)), 5.6
    m = [s.mau_san(), s.mau_san(), s.mau_san()]
    for j in range(int(D * v / 1.15) + 1):
        for i in (-1, 0, 1):
            zz = z + .58 + 1.15 * j
            tr = te + (zz - z) / v + .16 + .22 * float(s.r.random()) + .10 * abs(i)
            gx, gz, c = s.r.uniform(-2, 2), s.r.uniform(-2, 2), m[(i + j) % 3]
            def f(t, tr=tr, gx=gx, gz=gz, c=c, i=i, zz=zz):
                u = np.maximum(0, t - tr)
                return khoi(HOP, np.stack([0 * u + i * 1.15 + np.where((t > tr - .18) & (u == 0), .03 * np.sin(t * 90), 0), y - .17 - 9 * u * u, 0 * u + zz], 1), (.555, .17, .555), c, NHUA, .05, quay(gx * u, 0, gz * u))
            s.vat(ts, tr + 1.3, f)
            if i == 0:
                s.am.append((tr, 'gach'))
    s.cam(te + .05, 'sau')
    giua = te + D * .55
    s.toi(giua - .22, .3, y, z + v * (D * .55 - .22))
    s.toi(giua, .1, y - .32, z + v * D * .55, 'hut_chan')
    s.toi(giua + .30, -.2, y, z + v * (D * .55 + .30), 'nhay', h=.55, im=1)
    s.skien(giua - .05, 'suyt')
    s.chan(giua, .5)
    s.nhan(te + .10, 'CHẠY!!!', '#ff3b57')
    s.nhan(giua + .05, 'SUÝT RỚT!', '#ff8a1e')
    s.toi(te + D, 0, y, z + v * D)
    s.so(te, te + D)
    if a:
        s.bo(a, te + D * .72, (.4, 1.5, 1))
    s.cam(te + D + .05, 'can')
    s.duong(z + v * D, z + v * D + VT * max(.15, tk - te - D), y=y)
    s.toi(max(tk, te + D + .1), 0, y, z + v * D + VT * max(.15, tk - te - D))


def _bong(s, k):
    """Bóng khổng lồ theo chủ đề, bán kính 1."""
    if k in ('tuyet', 'tran_chau'):
        c = '#f7fbff' if k == 'tuyet' else '#3a2018'
        return np.stack([khoi(CAU, (0, 0, 0), (1, 1, 1), c)] + [khoi(CAU, (.86 * np.cos(a) * np.cos(b), .86 * np.sin(b), .86 * np.sin(a) * np.cos(b)), (.20,) * 3, '#dbeaf8' if k == 'tuyet' else '#5a382a') for a, b in ((0, 0), (1.3, .6), (2.6, -.4), (3.9, .8), (5.2, -.7))])
    m = {'da': ('#7a5048', '#ff8a3c'), 'keo': ('#ff6fa5', '#ffffff'), 'binh': ('#f6f8fd', '#2f57b8'), 'mang': ('#6fb356', '#3f7f38'), 'sao': ('#5a6ae0', '#ffd34a'), 'dua': ('#4fae4a', '#2c7a34'), 'den': ('#ff5a3c', '#ffd34a'), 'sach': ('#3f8fe0', '#ffd34a'), 'bi_ngo': ('#ff8a2e', '#4a7a3a')}[k]
    return np.stack([khoi(CAU, (0, 0, 0), (1, 1, 1), m[0])] + [khoi(XUYEN, (0, 0, 0), (1.02, .55, 1.02), m[1], R=quay(a, 0, b)) for a, b in ((0, 0), (np.pi / 2, 0), (0, np.pi / 2))])


@moc(1.2, 3.0)
def bong(s, ts, te, tk, a):
    s.cam(ts, 'ngang')
    z = s.chay_toi(te, w=2.0)
    y, D = s.p[1], max(2.2, tk - te - 1.1)
    v, R = 5.8, 1.45
    s.duong(z, z + v * D + 9, 2.0, y)
    ne = te + D
    K = _bong(s, s.cd['roi'])
    def f(t):
        u = np.clip((t - te) / D, 0, 1)
        cach = 8.5 - 5.3 * u ** .8
        ra = np.maximum(0, t - ne - .12)                       # hụt mất người chơi thì bóng văng khỏi mép trái, không lăn tiếp trước ống kính
        zz = z + v * (np.minimum(t, ne + .35) - te) - cach + np.minimum(ra, .6) * 2
        h = np.maximum(0, 6.5 * np.clip(1 - (t - te + .55) / .55, 0, 1) ** 1.0) + .30 * np.abs(np.sin((t - te) * 6)) * (t > te)
        rot = np.maximum(0, ra - .30) ** 2 * 16
        return dat_nhom(K, np.stack([-6.5 * ra, y + R + h - rot, zz], 1), quay(zz / R, 0, 3 * ra), R)
    s.vat(te - .6, tk + 2.5, f)
    s.chan(te, 1)
    s.am += [(te, 'dam'), (te + .1, 'lan')]
    s.skien(te + .05, 'bi_duoi', manh=1)
    s.nhan(te + .10, str(s.r.choice(['BÓNG KHỔNG LỒ!', 'NÓ TỚI KÌA!', 'CHẠY LẸ!'])), '#ff3b57')
    s.cam(te + .02, 'duoi')
    s.so(te, ne)
    for i, q in enumerate(np.arange(te + .5, ne - .2, .55)):
        s.toi(q, .45 * (-1) ** i, y, z + v * (q - te))
    s.toi(ne, 0, y, z + v * D)
    s.san(z + v * D - .2, z + v * D + 3.2, 3.0, 1.0, y)
    s.toi(ne + .32, 2.9, y, z + v * D + 1.4, 'nhay', h=.8)
    s.skien(ne + .05, 'ne')
    s.hep.append((ne - .1, tk, .35))
    if a:
        s.bo(a, ne + .35, (-1, 8, 7))
    s.cam(ne + .1, 'ngang_trai')
    s.toi(max(tk - .5, ne + .4), 2.9, y, z + v * D + 1.6, 'dung')
    s.toi(max(tk, ne + .8), 0, y, z + v * D + 3.4)
    s.cam(ne + .55, 'can')


@moc(1.9, 1.5)
def bua(s, ts, te, tk, a):
    nhip(s, ts, te)
    z = s.chay_toi(te - .75)
    y = s.p[1]
    s.duong(z, z + 9, y=y)
    for i in range(3):
        zz, tq, P = z + 1.0 + 3.0 * i, te - .55 + .6 * i, 1.25
        pha = np.pi / 2 if i != 1 else np.pi / 2 - .75
        s.tinh += [khoi(HOP, (2.35 * q, y + 2.2, zz), (.14, 2.5, .14), '#5a5470', NHUA, .04) for q in (1, -1)] + [khoi(HOP, (0, y + 4.75, zz), (2.6, .16, .2), '#5a5470', NHUA, .05)]
        def f(t, zz=zz, tq=tq, pha=pha, i=i):
            g = 1.05 * np.sin(2 * np.pi * (t - tq) / P + pha) * (-1) ** i
            k = np.stack([khoi(HOP, (0, -1.7, 0), (.06, 1.7, .06), '#c9c4d8', KIMLOAI, .02), khoi(TRU, (0, -3.55, 0), (.55, .75, .55), '#ff4d5f', NHUA, R=quay(0, 0, np.pi / 2)), khoi(TRU, (0, -3.55, 0), (.58, .12, .58), '#ffd34a', NHUA, R=quay(0, 0, np.pi / 2))])
            return dat_nhom(k, np.tile([0, y + 4.65, zz], (len(t), 1)), quay(0 * g, 0, g))
        s.vat(ts, tk + 1.5, f)
        s.am.append((tq, 'vut'))
    s.toi(te - .55, 0, y, z + 1.0)
    s.toi(te + .05, 0, y, z + 4.0)
    s.skien(te + .05, 'suyt' if s.r.random() < .5 else 'ne')
    s.toi(te + .65, 0, y, z + 7.0)
    if a:
        s.bo(a, te + .32, (-6, 5, 1))
        s.chan(te + .3, .6)
    s.nhan(te + .15, 'SÁT NÚT!', '#25b864')
    t = te + 1.05
    s.toi(t, 0, y, z + 9)
    s.cam(te + .95, 'can')
    s.duong(z + 9, z + 9 + VT * max(.1, tk - t), y=y)
    s.toi(max(tk, t + .1), 0, y, z + 9 + VT * max(.1, tk - t))


@moc(2.4, 1.9)
def cua(s, ts, te, tk, a):
    s.cam(ts, 'truoc')
    z = s.chay_toi(te - 1.5)
    y, sai = s.p[1], (a or 'sai').startswith('sai')
    s.san(z, z + 5.2, w=2.7, y=y)
    zc = z + 3.6
    b = 1 if s.r.random() < .5 else -1
    m = '#8a6ad8'
    s.tinh += [khoi(HOP, (0, y + 3.15, zc), (2.9, .75, .22), m, NHUA, .08)] + [khoi(HOP, (x, y + 1.25, zc), (.28, 1.25, .22), m, NHUA, .06) for x in (-2.6, 0, 2.6)]
    for x, c, chu in ((1.3, '#ff5d6c', '1'), (-1.3, '#3fa0ff', '2')):
        mo = (te - .02) if x * b > 0 else (te + (1.25 if sai else .1))
        def f(t, x=x, c=c, mo=mo):
            g = 1.9 * np.clip((t - mo) / .16, 0, 1)
            return dat_nhom(np.stack([khoi(HOP, (-.98, 1.2, 0), (.98, 1.18, .09), c, NHUA, .05), khoi(CAU, (-1.75, 1.15, -.15), (.11,) * 3, '#ffd34a', KIMLOAI), khoi(HOP, (-.98, 1.75, -.06), (.55, .35, .06), '#ffffff', NHUA, .04)]), np.tile([x + .98, y, zc], (len(t), 1)), quay(0, g, 0))
        s.vat(ts, tk + 2, f)
        s.bang_chu.append((chu, '#2f2b3a', (x, y + 3.15, zc - .25), (.42, .42, .05)))
    s.cam(te - 1.45, 'sau_cao')
    s.skien(te - 1.1, 'chon')
    s.lui.append((None, te - 1.5, max(te + 1.4, tk - .5) if sai else te + .2, -4.6 if sai else -1.9))
    s.toi(te - .85, .9 * b * .2, y, z + 1.6)
    s.toi(te - .35, 1.3 * b, y, z + 1.9, 'dung')
    s.toi(te, 1.3 * b, y, zc - .8)
    s.phim.append((te - .1, 'E', .2))
    s.hep.append((te - 1.3, tk, .5) if not sai else (tk - .5, tk, .35))
    if sai:
        def g(t):
            u = np.clip((t - te) / .10, 0, 1) - .9 * np.clip((t - te - .55) / .4, 0, 1)
            d = .2 + 2.0 * u
            k = [khoi(HOP, np.stack([0 * t + 1.3 * b, 0 * t + y + 1.15, zc + .3 - d], 1), (.42, .40, .36), '#e8333f', NHUA, .2), khoi(HOP, np.stack([0 * t + 1.3 * b + .36, 0 * t + y + 1.05, zc + .35 - d], 1), (.14, .18, .18), '#e8333f', NHUA, .1)]
            k += [khoi(XUYEN, np.stack([0 * t + 1.3 * b, 0 * t + y + 1.15, zc + .6 - d * (1 - j / 6)], 1), (.24, .5, .24), '#c9c4d8', KIMLOAI, R=quay(np.pi / 2)) for j in range(6)]
            return np.stack(k, 1)
        s.vat(te - .01, te + 1.1, g)
        s.skien(te + .04, 'bi_danh')
        s.am.append((te + .03, 'bop'))
        s.chan(te + .03, 1)
        s.nhan(te + .05, 'BỐP!', '#ff3b57')
        s.toi(te + .05, 1.3 * b, y, zc - 1.2)
        s.toi(te + .60, .6 * b, y, zc - 4.6, 'vang', h=1.5)
        s.hat.append((te + .6, 'bui', s.p.copy()))
        s.the.append((te + .6, max(te + 1.25, tk - .95), 'buon'))
        s.toi(max(te + 1.25, tk - .95), .6 * b, y, zc - 4.6, 'dung')
        s.cam(te + .55, 'can')
        s.toi(max(te + 1.8, tk - .2), -1.3 * b, y, zc + .4)
        s.cam(max(te + 1.3, tk - .7), 'sau')
        s.san(z + 5.2, zc + 4, y=y)
        s.toi(max(tk, te + 1.9), 0, y, zc + 2.0)
        s.duong(zc + 4, zc + 4.1, y=y)
        s.p[2] = zc + 2.0
        s.san(zc + 1.6, zc + 2.1, y=y)
    else:
        s.nhan(te + .05, 'ĐÚNG CỬA!', '#25b864')
        s.skien(te + .1, 'nhat')
        s.am.append((te, 'dung'))
        if a and ':' in a:
            s.bo(a.split(':')[1], te + .25, (-3.5 * b, 7, -3))
        s.toi(te + .5, 1.0 * b, y, zc + 1.6)
        s.duong(z + 5.2, zc + 1.6 + VT * (tk - te - .5), y=y)
        s.toi(tk, 0, y, zc + 1.6 + VT * (tk - te - .5))
        s.cam(te + .6, 'can')


@moc(1.4, 2.3)
def truot(s, ts, te, tk, a):
    nhip(s, ts, te)
    z = s.chay_toi(te)
    y, D = s.p[1], 1.7
    L, h = 13., 4.2
    g = np.arctan2(h, L)
    d = np.hypot(L, h) / 2
    s.tinh += [khoi(HOP, (0, y - h / 2 - .2, z + L / 2), (1.5, .2, d + .1), s.mau_san(), DAANH, .06, quay(g))] + [khoi(HOP, (1.55 * q, y - h / 2 + .1, z + L / 2), (.12, .42, d + .1), '#ffffff', NHUA, .08, quay(g)) for q in (1, -1)]
    s.the.append((te, te + D, 'truot'))
    s.skien(te + .1, 'bay_len')
    s.am.append((te, 'truot'))
    s.nhan(te + .1, 'TRƯỢT NÈ!', '#33b6ff')
    for i in range(5):
        u = .15 + .16 * i
        s.xu.append((te + D * u ** .5 * .98, (.5 * (-1) ** i, y - h * u + .8, z + L * u)))
    s.cam(te + .02, 'duoi')
    for u in (.25, .5, .75, 1):
        s.toi(te + D * u ** .6, .5 * np.sin(u * 9) * (u < 1), y - h * u, z + L * u, 'truot')
    y -= h
    s.p[1] = y
    t = te + D
    s.hat.append((t, 'bui', s.p.copy()))
    if a:
        s.bo(a, te + D * .7, (4, 5, 3))
    s.cam(t + .1, 'can')
    s.duong(z + L, z + L + VT * max(.2, tk - t), y=y)
    s.toi(max(tk, t + .2), 0, y, z + L + VT * max(.2, tk - t))


@moc(1.4, 2.2)
def bat(s, ts, te, tk, a):
    nhip(s, ts, te)
    z = s.chay_toi(te)
    y = s.p[1]
    def f(t):
        u = np.clip(1 - np.abs(t - te) / .12, 0, 1)
        return dat_nhom(np.stack([khoi(TRU, (0, .28, 0), (1.05, .10, 1.05), '#ff4f8a'), khoi(XUYEN, (0, .30, 0), (1.12, .55, 1.12), '#ffffff'), khoi(TRU, (0, .05, 0), (.9, .2, .9), '#3a3548')]), np.stack([0 * t, y - .25 * u - .05, 0 * t + z + .2], 1))
    s.san(z - .1, z + 1.5, y=y)
    s.vat(ts, tk + 1, f)
    s.toi(te + 1.5, 0, y + 1.6, z + 8.2, 'nhay', h=5.2, im=1)
    s.phim.append((te - .06, 'SPACE', .3))
    s.am += [(te, 'bat'), (te + 1.5, 'dap')]
    s.skien(te + .1, 'bay_len')
    s.the.append((te + .25, te + 1.2, 'bay'))
    s.nhan(te + .15, 'BAY LUÔN!', '#33b6ff')
    for i in range(5):
        u = .2 + .15 * i
        s.xu.append((te + 1.5 * u, (0, y + 1.6 * u + 4 * 5.2 * u * (1 - u) + .8, z + 8.2 * u)))
    s.cam(te + .05, 'duoi_thap')
    s.hep.append((te - .3, te + 1.5, .5))
    y += 1.6
    s.hat.append((te + 1.5, 'bui', s.p.copy()))
    if a:
        s.bo(a, te + .9, (5, 7, 2))
    t = te + 1.5
    s.cam(t - .1, 'can')
    s.san(z + 6.9, z + 9.2, y=y, w=2.1)
    s.duong(z + 9.2, z + 8.2 + VT * max(.4, tk - t), y=y)
    s.toi(max(tk, t + .2), 0, y, z + 8.2 + VT * max(.2, tk - t))


@moc(1.3, 3.2)
def quai(s, ts, te, tk, a):
    s.cam(ts, 'truoc')
    z = s.chay_toi(te, w=2.0)
    y, D, v = s.p[1], max(2.4, tk - te - 1.0), 5.9
    s.duong(z, z + v * D + 1, 2.0, y)
    than, ham = cd.quai(s.cd['quai'])
    zk, ne = z + v * D, te + D
    def f(t):
        u = np.clip((t - te) / D, 0, 1)
        zz = np.minimum(z + v * (t - te) - (7.5 - 5.0 * u), zk - .35)
        h = np.where(t < te, 7 * np.clip((te - t) / .5, 0, 1), .5 * np.abs(np.sin((t - te) * 7.5)) * (t < ne + .45))
        g = .22 + .22 * np.sin((t - te) * 15)
        p = np.stack([.3 * np.sin((t - te) * 3.1) * (t < ne), y + h, zz], 1)
        be = np.clip((t - ne - .42) / .1, 0, 1) * np.clip(1 - (t - ne - .8) / .5, 0, 1)
        R = quay(-.12 - .2 * be, 0, .08 * np.sin((t - te) * 7.5))
        return np.concatenate([dat_nhom(than, p, R, 1.15), dat_nhom(ham, p + np.einsum('nij,j->ni', R, np.array([0, 1.52, 0])), R @ quay(-g), 1.15)], 1)
    s.vat(te - .5, tk, f)                              # hết nhịp thì dọn quái và cánh cổng, nếu không máy quay sau lưng của nhịp kế nằm kẹt sau cổng
    def c(t):
        return khoi(HOP, np.stack([0 * t, y + 4.6 - 3.1 * np.clip((t - ne - .18) / .16, 0, 1), 0 * t + zk + 1.15], 1), (1.9, 1.5, .18), '#5a5470', KIMLOAI, .06)
    s.vat(ts, tk, c)
    s.tinh += [khoi(HOP, (2.1 * q, y + 3, zk + 1.15), (.22, 3.1, .30), '#3a3548', NHUA, .05) for q in (1, -1)]
    s.chan(te, .8)
    s.am += [(te, 'dam'), (te + .1, 'gam'), (ne + .22, 'dam'), (ne + .45, 'bop')]
    s.skien(te + .05, 'bi_duoi')
    s.nhan(te + .1, str(s.r.choice(['QUÁI VẬT!', 'NÓ ĐÓI KÌA!', 'CHẠY ĐI!'])), '#ff3b57')
    s.cam(te + .02, 'duoi')
    s.so(te, ne)
    for i, q in enumerate(np.arange(te + .6, ne - .2, .7)):
        s.toi(q, .5 * (-1) ** i, y, z + v * (q - te))
    s.toi(ne + .42, 0, y, zk + 2.6)
    s.chan(ne + .45, .8)
    s.nhan(ne + .48, 'RẦM!', '#25b864')
    s.hep.append((te, tk, .55))
    if a:
        s.bo(a, te + D * .55, (5, 7, -2))
    s.duong(zk + 1, zk + 2.6 + VT * max(.2, tk - ne - .42), y=y)
    s.toi(max(tk, ne + .7), 0, y, zk + 2.6 + VT * max(.28, tk - ne - .42) * .55)
    s.cam(ne + .40, 'can')


@moc(1.5, 2.8)
def dang(s, ts, te, tk, a):
    nhip(s, ts, te)
    z = s.chay_toi(te)
    y0 = y = s.p[1]
    n = max(3, int((tk - te - .7) / .74))
    s.skien(te, 'bi_duoi', manh=.95)
    s.am.append((te, 'dang'))
    s.nhan(te + .1, 'NÓ DÂNG LÊN!', '#ff3b57')
    s.cam(te + .05, 'sau_cao')
    t = te
    for i in range(n):
        x = .75 * (-1) ** i if i < n - 1 else 0
        y += .55
        z += 2.3
        s.san(z - .85, z + .85, x, 1.0, y)
        s.toi(t + .50, x, y, z, 'nhay', h=.75)
        t += .50
        if i < n - 1:
            s.toi(t + .24, x, y, z + .45)
            t, z = t + .24, z + .45
        if i == n // 2:
            s.skien(t - .1, 'suyt')
            s.cam(t, 'truoc')
    s.hep.append((te - .4, t + .2, .2))
    if a:
        s.bo(a, te + .62 * n * .74, (2, 1, -2))
    s.nang.append((te, t))
    s.cam(t + .1, 'can')
    s.duong(z + .85, z + VT * max(.5, tk - t), y=y)
    s.toi(max(tk, t + .2), 0, y, z + VT * max(.2, tk - t))


@moc(1.3, 2.6)
def mua(s, ts, te, tk, a):
    nhip(s, ts, te, 'ngang')
    z = s.chay_toi(te - .9, w=2.2)
    y, D, v = s.p[1], tk - te + .2, 4.2
    s.duong(z, z + v * (D + .7) + 2, 2.2, y)
    K = cd.vat_roi(s.cd['roi'])
    L = []
    for i, tr in enumerate(np.arange(te - .7, te + D - .5, .27)):
        zz = z + v * (tr - te + .9) + s.r.uniform(.3, 2.6)
        x = s.r.choice([-1, 1]) * s.r.uniform(.9, 1.9)
        if i == 3:
            tr, x, zz = te, .1, z + v * .9 + .95
        L.append((tr, x, zz))
        g = s.r.uniform(-3, 3, 2)
        def f(t, tr=tr, x=x, zz=zz, g=g):
            u = t - tr
            h = np.where(u < 0, 11 * -u + 4 * u * u, np.abs(np.sin(np.minimum(u * 5, np.pi))) * .55)
            tan = np.clip(1 - (u - 1.3) / .25, 0, 1)
            return dat_nhom(K, np.stack([x + np.maximum(0, u) * np.sign(x) * .5, y + .5 + h, 0 * t + zz], 1), quay(g[0] * np.minimum(u, .6), 0, g[1] * np.minimum(u, .6)), tan)
        s.vat(tr - 1.1, tr + 1.55, f)
        s.am.append((tr, 'rot_nho'))
        s.hat.append((tr, 'bui', np.array([x, y, zz])))
    s.toi(te - .08, .1, y, z + v * .82)
    s.toi(te + .18, -1.0, y, z + v * .95, 'nhay', h=.5)
    s.skien(te, 'suyt')
    s.chan(te, .6)
    s.nhan(te - .6, 'MƯA GÌ VẬY?', '#33b6ff')
    for i, q in enumerate(np.arange(te + .6, tk - .4, .5)):
        s.toi(q, .6 * (-1) ** i, y, z + v * (q - te + .9))
    s.so(te, tk - .6)
    if a:
        s.bo(a, te + .75, (-2, 5, -4))
    s.cam(te + .35, 'truoc')
    s.toi(tk, 0, y, z + v * (tk - te + .9))


@moc(1.2, 1.9)
def xu(s, ts, te, tk, a):
    s.cam(ts, 'truoc')
    s.cam(max(ts + .8, te - 1.1), 'sau')
    z = s.chay_toi(te - .6)
    y = s.p[1]
    n = 7
    s.duong(z, z + VT * (tk - te + .6), y=y)
    t0 = te - .6
    for i in range(n):
        q = t0 + .18 * (i + 1)
        x = .8 * np.sin(i * .9)
        s.xu.append((q, (x, y + .75, z + VT * (q - t0))))
        if i % 2:
            s.toi(q, x, y, z + VT * (q - t0))
    s.skien(te, 'nhat')
    t = t0 + .18 * n
    if a == 'gia':
        zg = z + VT * (t - t0) + 2.4
        def f(t_):
            g = np.clip((t_ - t - .55) / .35, 0, 1) ** 2 * 1.5
            k = np.stack([khoi(TRU, (0, 1.25, 0), (1.15, .06, 1.15), '#ffc62e', KIMLOAI, R=quay(np.pi / 2)), khoi(TRU, (0, 1.25, -.05), (.85, .05, .85), '#ffe27a', KIMLOAI, R=quay(np.pi / 2)), khoi(HOP, (0, .6, .5), (.07, .8, .07), '#a87848', NHUA, .02, quay(.5))])
            return dat_nhom(k, np.tile([0, y, zg], (len(t_), 1)), quay(g, 0, 0))
        s.vat(ts, tk + 2, f)
        s.toi(t + .48, 0, y, zg - .75)
        s.toi(t + .95, 0, y, zg - .75, 'dung')
        s.skien(t + .62, 'bat_ngo')
        s.am.append((t + .9, 'xep'))
        s.nhan(t + .75, 'ĐỒ GIẢ!', '#ff8a1e')
        s.cam(t + 1.0, 'can')
        t += 1.0
        s.toi(max(t + .4, tk - .5), 0, y, zg - .75, 'dung')
        s.toi(max(t + .9, tk), 0, y, zg + 1.6)
        s.duong(zg, zg + 2, y=y)
    else:
        s.nhan(te, 'XU NÈ!', '#ffb300')
        s.cam(t + .1, 'can')
        s.toi(tk, 0, y, z + VT * (tk - t0))


@moc(2.3, 1.8)
def cau(s, ts, te, tk, a):
    s.cam(ts, 'truoc')
    s.cam(te - 1.5, 'sau')
    z = s.chay_toi(te - 1.3)
    y, v = s.p[1], 2.3
    D = 1.3 + max(1.0, min(1.8, tk - te - .8))
    s.tinh += [khoi(HOP, (0, y - .12, z + v * D / 2), (.20, .12, v * D / 2 + .1), '#c98a4a', NHUA, .04)]
    s.hep.append((te - 1.5, te - 1.3 + D + .1, 0))
    s.the.append((te - 1.3, te - 1.3 + D, 'thang_bang'))
    s.toi(te, 0, y, z + v * 1.3)
    s.skien(te, 'suyt')
    s.nghi.append((te - .05, te + .75, .30))
    s.nhan(te + .05, 'GIỮ THĂNG BẰNG!', '#ff8a1e', 1)
    s.am.append((te, 'lung_lay'))
    t = te - 1.3 + D
    s.cam(te + .05, 'truoc')
    s.toi(t, 0, y, z + v * D)
    if a:
        s.bo(a, te + .55, (-2.2, 2, .5))
    s.duong(z + v * D, z + v * D + VT * max(.3, tk - t), y=y)
    s.toi(max(tk, t + .2), 0, y, z + v * D + VT * max(.2, tk - t))
    s.cam(t + .05, 'can')


@moc(3.0, 2.6)
def gia(s, ts, te, tk, a):
    nhip(s, ts, te - 1.1)
    z = s.chay_toi(te - 1.15)
    y = s.p[1]
    s._y0 = y
    zc = z + 2.0
    s.cong(zc, a or 'ĐÍCH', '#22a84a', y)
    _cup(s, (1.15, y, zc + 1.4), ts, te + 1.2)
    s.toi(te - .85, 0, y, zc + .2)
    for q in (1, -1):
        def f(t, q=q):
            g = 1.5 * np.clip((t - te) / .18, 0, 1) ** 1.5 * q
            return dat_nhom(khoi(HOP, (-.95 * q, -.16, 0), (.95, .16, 2.3), '#ffd23e', SAN, .05, ex=(.8, 0))[None], np.tile([1.9 * q, y, zc + .6], (len(t), 1)), quay(0, 0, g))
        s.vat(ts, te + 1.4, f)
    s.san(z - .1, zc - 1.7, y=y)
    s.the.append((te - .85, te - .05, 'mung'))
    s.skien(te - .9, 'thang')
    s.hat.append((te - .8, 'phao', np.array([0, y + 3.2, zc])))
    s.am += [(te - .85, 'vui'), (te, 'cua_sap'), (te + .35, 'a'), (te + 1.05, 'thua')]
    s.im_lang = 1
    s.im.append((te - .03, te + 1.5))
    s.cam(te - .8, 'rong')
    s.toi(te, 0, y, zc + .2, 'dung')
    s.skien(te + .02, 'dich_gia')
    s.lui.append((None, te - 1.5, te + 1.42, -3.1))
    s.toi(te + .38, 0, y, zc + .2, 'hoang')
    s.cam(te + .36, 'roi')
    s.toi(te + 1.15, 0, y - 5.2, zc + .2, 'roi')
    s.skien(te + .36, 'rot')
    s.nhan(te + .40, 'ÁÁÁÁ!', '#ff3b57')
    s.skien(te + 1.25, 'thua')
    z2 = s.hoi_sinh(te + 1.45)
    _ket_doan(s, te + 1.45, tk, z2)


def _ket_doan(s, t, tk, z2):
    """Đứng lại một nhịp sau khi hồi sinh rồi chạy tiếp."""
    y, z = s.p[1], s.p[2]
    nghi = max(t + .5, tk - .7)
    s.the.append((t, nghi, 'buon'))
    s.toi(nghi, 0, y, z, 'dung')
    s.skien(nghi - .2, 'choi_lai')
    s.phim.append((nghi - .2, 'CLICK', .15))
    s.duong(z2, z + VT * (max(tk, nghi + .3) - nghi) + .1, y=y)
    s.toi(max(tk, nghi + .3), 0, y, z + VT * (max(tk, nghi + .3) - nghi))
    s.cam(nghi - .05, 'sau')


def _cup(s, p, a, b):
    k = np.stack([khoi(TRU, (0, .12, 0), (.42, .12, .42), '#3a3548'), khoi(TRU, (0, .42, 0), (.09, .22, .09), '#ffc62e', KIMLOAI), khoi(CAU, (0, .95, 0), (.36, .40, .36), '#ffc62e', KIMLOAI), khoi(TRU, (0, 1.18, 0), (.38, .10, .38), '#ffd95a', KIMLOAI), khoi(XUYEN, (.40, .98, 0), (.20, .30, .20), '#ffc62e', KIMLOAI, R=quay(np.pi / 2)), khoi(XUYEN, (-.40, .98, 0), (.20, .30, .20), '#ffc62e', KIMLOAI, R=quay(np.pi / 2))])
    s.vat(a, b, lambda t: dat_nhom(k, np.tile(p, (len(t), 1)) + np.stack([0 * t, .05 * np.sin(t * 3), 0 * t], 1), quay(0, t * 1.2, 0)))


@moc(2.0, 2.0)
def dich(s, ts, te, tk, a):
    nhip(s, ts, te)
    z = s.chay_toi(te - .3)
    y = s.p[1]
    zc = z + 1.5
    s.san(z, zc + 4, w=2.4, y=y, m='#ffd23e', o=.8)
    s.cong(zc, a or 'ĐÍCH', '#22a84a', y)
    _cup(s, (1.3, y, zc + 1.2), ts, tk + 2)
    s.toi(te, 0, y, zc + .8)
    s.toi(tk, 0, y, zc + .8, 'dung')
    s.the.append((te, tk, 'mung'))
    s.skien(te, 'thang')
    s.am += [(te, 'vui'), (te + .1, 'phao')]
    s.hat += [(te + .05, 'phao', np.array([0, y + 3.3, zc + .5])), (te + .9, 'phao', np.array([0, y + 3.6, zc + 1]))]
    s.nhan(te + .05, 'THẮNG RỒI!', '#25b864', 1.1)
    s.cam(te - .02, 'rong')
    s.cam(te + 1.2, 'can')


@moc(1.3, 2.7)
def rot(s, ts, te, tk, a):
    nhip(s, ts, te, 'ngang')
    z = s.chay_toi(te)
    y = s.p[1]
    s._y0 = y
    def f(t):
        u = np.maximum(0, t - te + .1)
        return khoi(HOP, np.stack([0 * t, y - .2 - 5 * u * u, 0 * t + z + 1.5], 1), (1.5, .2, 1.45), s.cd['san'][2], NHUA, .08, quay(.9 * u, 0, .3 * u))
    s.vat(ts, te + 1.3, f)
    s.am += [(te, 'gach'), (te + .3, 'a'), (te + .95, 'thua')]
    s.toi(te + .25, .1, y - .1, z + 1.3, 'hoang')
    s.lui.append((None, te - .6, te + 1.28, -1.3))
    s.skien(te + .05, 'rot')
    s.cam(te + .1, 'roi')
    s.toi(te + 1.0, .3, y - 5, z + 2.2, 'roi')
    s.im.append((te + .05, te + 1.35))
    s.nhan(te + .3, str(s.r.choice(['ÁÁÁÁ!', 'RỚT RỒI!', 'ỐI ỐI!'])), '#ff3b57')
    s.skien(te + 1.1, 'thua')
    z2 = s.hoi_sinh(te + 1.3)
    _ket_doan(s, te + 1.3, tk, z2)


@moc(2.5, 1.5)
def dien(s, ts, te, tk, a):
    s.cam(ts, 'truoc')
    z = s.chay_toi(te - 1.35)
    y = s.p[1]
    s.cam(te - 1.5, 'sau')
    s.duong(z, z + 8.5, y=y)
    s.toi(te, 0, y, z + .6, 'dung')
    s.skien(te - 1.1, 'dung_yen')
    s.lui.append((None, te - 1.4, te + .1, -1.0))
    m = '#ff2f6a'
    for i in range(3):
        zz = z + 2.0 + 2.1 * i
        s.tinh += [khoi(TRU, (1.75 * q, y + 1.1, zz), (.18, 1.2, .18), '#3a3548') for q in (1, -1)] + [khoi(CAU, (1.75 * q, y + 2.4, zz), (.24,) * 3, m, SANG, ex=(.8, 0)) for q in (1, -1)]
        tat, bat_lai = te - .05 + .12 * i, te + .62 + .36 * i
        def f(t, zz=zz, tat=tat, bl=bat_lai):
            co = ((t < tat) | (t > bl)).astype(float)
            k = [khoi(TRU, np.stack([0 * t, 0 * t + y + .45 + .6 * j + .03 * np.sin(t * 40 + j), 0 * t + zz], 1), (.055, 1.65, .055), m, SANG, R=quay(0, 0, np.pi / 2), ex=(1.6, 0)) for j in range(3)]
            k = np.stack(k, 1)
            k[..., 12:15] *= co[:, None, None]
            return k
        s.vat(ts, tk + 2, f)
        s.am.append((bat_lai, 'dien'))
    s.am.append((te - 1.2, 'dien'))
    s.toi(te + 1.15, 0, y, z + 7.4)
    s.the.append((te, te + 1.1, 'so'))
    s.skien(te + .85, 'suyt')
    s.nhan(te + .02, 'CHẠY!', '#25b864', .6)
    s.hep.append((te - 1.2, tk, .6))
    if a:
        s.bo(a, te + 1.0, (-4, 6, -3))
        s.hat.append((te + 1.0, 'tia', np.array([-.5, y + 1, z + 4.3])))
    s.cam(te + 1.0, 'can')
    t = te + 1.15
    s.duong(z + 8.5, z + 7.4 + VT * max(.25, tk - t), y=y)
    s.toi(max(tk, t + .1), 0, y, z + 7.4 + VT * max(.1, tk - t))


@moc(1.7, 2.4)
def den(s, ts, te, tk, a):
    nhip(s, ts, te)
    z = s.chay_toi(te)
    y = s.p[1]
    giu = max(te + 1.5, tk - .8)
    s.duong(z, z + 9, y=y)
    zc = z + 6.5
    s.tinh += [khoi(HOP, (3.3, y + 1.6, zc), (.09, 1.9, .09), '#3a3548'), khoi(HOP, (1.7, y + 3.75, zc), (1.7, .09, .09), '#3a3548')]
    def f(t):
        do = ((t >= te) & (t < giu)).astype(float)
        rut = 3.4 * np.clip((t - giu - .1) / .5, 0, 1)        # đèn xanh thì rút lên nhường đường cho máy quay
        ks = [khoi(HOP, np.stack([0 * t, y + 3.2 + rut, 0 * t + zc], 1), (.45, 1.0, .32), '#2f2b3a', NHUA, .12)]
        for j, (c, b) in enumerate((('#ff2f3f', do), ('#3dff8a', 1 - do))):
            k = khoi(CAU, np.stack([0 * t, y + 3.62 - .84 * j + rut, 0 * t + zc - .26], 1), (.32, .32, .16), c, SANG)
            k[:, 16:19] *= (.12 + .88 * b)[:, None]
            k[:, 20] = 1.5 * b
            ks.append(k)
        return np.stack(ks, 1)
    s.vat(ts, tk + 2, f)
    s.the.append((te + .05, giu, 'dung_im'))
    s.toi(giu, 0, y, z + .12, 'dung')
    s.skien(te + .05, 'dung_yen')
    s.nhan(te, 'ĐÈN ĐỎ!', '#ff2f3f')
    s.nhan(giu, 'ĐÈN XANH!', '#25b864', .7)
    s.am += [(te, 'coi'), (giu, 'dung')]
    s.cam(te + .25, 'rong')
    if a:
        s.bo(a, te + .9, (1.5, 9, 1))
    s.cam(te + 1.5, 'can')
    s.cam(giu, 'sau')
    s.duong(z + 9, z + 9.5, y=y)
    s.toi(max(tk, giu + .3), 0, y, z + VT * max(.3, tk - giu))


MON = {
    'vit': lambda: np.stack([khoi(CAU, (0, .55, 0), (.75, .55, .85), '#ffd83a'), khoi(CAU, (0, 1.25, .35), (.45, .43, .43), '#ffd83a'), khoi(HOP, (0, 1.18, .82), (.20, .08, .20), '#ff8a2e', NHUA, .06), khoi(CAU, (.20, 1.38, .68), (.08, .10, .06), '#1d1820'), khoi(CAU, (-.20, 1.38, .68), (.08, .10, .06), '#1d1820'), khoi(NON, (0, .85, -.85), (.22, .3, .22), '#ffd83a', R=quay(-.9))]),
    'chuoi': lambda: np.stack([khoi(CAU, (0, .9 + .8 * np.sin(a) * .9, .8 * np.cos(a) - .5), (.24, .24, .26), '#ffe04a') for a in np.linspace(-1.1, 1.1, 8)] + [khoi(TRU, (0, 1.75, -.08), (.07, .12, .07), '#6a4a2a')]),
    'bong': lambda: np.stack([khoi(CAU, (x, 2.3 + q, z), (.42, .50, .42), c, NHUA) for x, q, z, c in ((0, .5, 0, '#ff5d73'), (.5, .1, .1, '#ffd34a'), (-.5, .15, .1, '#5ab8ff'), (.2, 0, -.4, '#8fe08a'))] + [khoi(TRU, (x, 1.1, 0), (.012, .8, .012), '#ffffff', R=quay(0, 0, g)) for x, g in ((0, 0), (.2, -.3), (-.2, .3))]),
    'tra': lambda: cd.coc(np.random.default_rng(3), .8),
    'bom': lambda: np.stack([khoi(CAU, (0, .75, 0), (.7,) * 3, '#2a2733'), khoi(TRU, (0, 1.5, 0), (.18, .12, .18), '#5a5470'), khoi(CAU, (.12, 1.8, 0), (.13,) * 3, '#ffb02e', SANG, ex=(1.5, 0)), khoi(CAU, (.25, .9, -.60), (.10,) * 3, '#ffffff'), khoi(CAU, (-.25, .9, -.60), (.10,) * 3, '#ffffff'), khoi(HOP, (0, .6, -.66), (.18, .04, .04), '#ffffff', NHUA, .03)]),
    'ga': lambda: np.stack([khoi(HOP, (0, .6, 0), (.45, .42, .55), '#ffffff', NHUA, .18), khoi(HOP, (0, 1.2, .35), (.26, .32, .24), '#ffffff', NHUA, .1), khoi(HOP, (0, 1.58, .35), (.06, .14, .20), '#ff3d4f', NHUA, .04), khoi(NON, (0, 1.2, .70), (.10, .14, .10), '#ffb02e', R=quay(np.pi / 2)), khoi(CAU, (.25, 1.3, .42), (.03, .06, .06), '#1d1820'), khoi(CAU, (-.25, 1.3, .42), (.03, .06, .06), '#1d1820'), khoi(TRU, (.15, .12, 0), (.04, .16, .04), '#ffb02e'), khoi(TRU, (-.15, .12, 0), (.04, .16, .04), '#ffb02e')]),
    'no': lambda: np.stack([khoi(HOP, (.42 * q, 1.0, 0), (.38, .30, .14), '#f28fb5', VAI, .1, quay(0, 0, .3 * q)) for q in (1, -1)] + [khoi(HOP, (.20 * q, .45, 0), (.11, .38, .06), '#f28fb5', VAI, .04, quay(0, 0, .3 * q)) for q in (1, -1)] + [khoi(CAU, (0, .95, 0), (.16, .16, .14), '#ffffff', VAI)]),
    'giay': lambda: np.stack([khoi(HOP, (0, 1.05, 0), (.62, .85, .03), '#fffaf0', NHUA, .02)] + [khoi(HOP, (-.05 - .06 * (i % 3), 1.55 - .24 * i, -.04), (.42 - .06 * (i % 3), .035, .012), '#5a5470' if i else '#e8333f', NHUA, .01) for i in range(6)] + [khoi(TRU, (0, 1.92 - 1.74 * q, 0), (.09, .70, .09), '#e0a878', DAT, R=quay(0, 0, np.pi / 2)) for q in (0, 1)]),
    'kem': lambda: np.stack([khoi(NON, (0, .65, 0), (.42, .62, .42), '#e0a566', DAT, R=quay(np.pi)), khoi(CAU, (0, 1.35, 0), (.50, .42, .50), '#ff9cc4'), khoi(CAU, (0, 1.85, 0), (.40, .36, .40), '#fff0c8'), khoi(CAU, (0, 2.28, 0), (.12,) * 3, '#e8333f')]),
    'meo': lambda: np.stack([khoi(HOP, (0, .55, 0), (.42, .40, .60), '#f5a04a', NHUA, .18), khoi(HOP, (0, 1.15, .45), (.42, .36, .34), '#f5a04a', NHUA, .14)] + [khoi(NON, (.25 * q, 1.60, .45), (.14, .16, .10), '#f5a04a') for q in (1, -1)] + [khoi(CAU, (.17 * q, 1.2, .79), (.07, .09, .03), '#1d1820') for q in (1, -1)] + [khoi(CAU, (0, 1.05, .80), (.05, .04, .03), '#ff7f9a'), khoi(HOP, (0, 1.05, -.70), (.07, .42, .07), '#f5a04a', NHUA, .05, quay(-.3))]),
}


@moc(2.0, 2.3)
def hop(s, ts, te, tk, a):
    s.cam(ts, 'truoc')
    z = s.chay_toi(te - .8)
    y = s.p[1]
    s.san(z, z + 5, w=2.1, y=y)
    zc = z + 2.7
    K = MON[a or 'vit']()
    s.cam(te - .9, 'sau')
    def f(t):
        g = 2.0 * np.clip((t - te) / .15, 0, 1)
        lac = .06 * np.sin(t * 38) * ((t > te - .55) & (t < te))
        p = np.tile([0, y, zc], (len(t), 1))
        h = dat_nhom(np.stack([khoi(HOP, (0, .5, 0), (.75, .5, .75), '#7a5ae0', NHUA, .06), khoi(HOP, (0, .5, 0), (.78, .5, .12), '#ffd34a', NHUA, .03), khoi(HOP, (0, .5, 0), (.12, .5, .78), '#ffd34a', NHUA, .03)]), p, quay(0, 0, lac))
        n = dat_nhom(np.stack([khoi(HOP, (0, .12, -.78), (.80, .12, .80), '#8f72f0', NHUA, .06), khoi(HOP, (0, .15, -.78), (.82, .12, .13), '#ffd34a', NHUA, .03)]), p + [0, 1.0, .78], quay(-g * -1, 0, lac))
        return np.concatenate([h, n], 1)
    s.vat(ts, tk + 2, f)
    def g(t):
        u = np.clip((t - te) / .35, 0, 1)
        co = u * (1 + .35 * np.exp(-(t - te) * 5) * np.sin((t - te) * 22))
        return dat_nhom(K, np.stack([0 * t, y + 1.0 * u + .12 * np.abs(np.sin((t - te) * 5)), 0 * t + zc], 1), quay(0, np.pi + .35 * np.sin((t - te) * 4), 0), np.maximum(co, 0))
    s.vat(te, tk + 2, g)
    s.toi(te - .45, 0, y, z + .9)
    s.toi(max(tk - .75, te + 1.2), 0, y, z + .9, 'dung')
    s.phim.append((te - .15, 'E', .2))
    s.skien(te - .7, 'chon')
    s.skien(te + .05, 'bat_ngo')
    s.lui.append((None, te - .9, tk - .3, -.5))
    s.am += [(te, 'mo_hop')]
    s.hat.append((te, 'sao', np.array([0, y + 1.4, zc])))
    s.nhan(te + .1, '?!?', '#a05aff')
    s.cam(te + .7, 'ben_hop')
    s.toi(max(tk - .45, te + 1.45), 1.35, y, z + 2.2)
    s.toi(max(tk, te + 1.9), 0, y, z + 4.8)
    s.cam(max(tk - .75, te + 1.2), 'sau')
    s.hep.append((te - .8, tk, .9))


@moc(1.5, 3.0)
def canh(s, ts, te, tk, a):
    nhip(s, ts, te)
    z = s.chay_toi(te)
    y, D = s.p[1], max(2.3, tk - te - .7)
    L = 6.0 * D
    K = np.stack([khoi(CAU, (x, 2.9 + q, zz), (.38, .46, .38), c) for x, q, zz, c in ((0, .5, 0, '#ff5d73'), (.45, .1, .1, '#ffd34a'), (-.45, .15, .1, '#5ab8ff'), (.18, 0, -.38, '#8fe08a'), (-.25, .05, -.3, '#c78bff'))])
    s.bam.append((te, te + D, K))
    s.the.append((te, te + D, 'vay' if a == 'vay' else 'bay'))
    for i in range(1, 9):
        u = i / 8
        s.toi(te + D * u, .9 * np.sin(u * 2 * np.pi) * (i < 8), y + 2.4 * np.sin(np.pi * u) + .25 * np.sin(u * 25) * (i < 8), z + L * u, 'bay')
        if i < 8:
            s.xu.append((te + D * u, (.9 * np.sin(u * 2 * np.pi), y + 2.4 * np.sin(np.pi * u) + 1, z + L * u)))
    s.skien(te + .1, 'bay_len')
    s.nhan(te + .1, 'BAY NÈ!', '#33b6ff')
    s.am += [(te, 'bat'), (te + D, 'dap')]
    s.hep.append((te, te + D, .9))
    s.cam(te + .05, 'bay')
    s.cam(te + D * .55, 'bay_truoc')
    t = te + D
    s.cam(t, 'can')
    s.p = np.array([0, y, z + L])
    s.san(z + L - 1.6, z + L + 1.5, y=y, w=2.1)
    s.duong(z + L + 1.5, z + L + VT * max(.35, tk - t), y=y)
    s.toi(max(tk, t + .2), 0, y, z + L + VT * max(.2, tk - t))


@moc(1.0, 1.6)
def ket(s, ts, te, tk, a):
    z = s.chay_toi(ts + .35)
    y = s.p[1]
    s.san(z, z + 3, w=2.3, y=y)
    s.toi(tk, 0, y, z + .1, 'dung')
    dang = {'buon': 'buon', 'vui': 'vay', 'cuoi': 'cuoi_om', 'chi': 'chi', 'mung': 'mung'}.get(a or 'vui', 'vay')
    s.the.append((ts + .4, tk, dang))
    s.skien(te, {'buon': 'thua', 'vui': 'nhat', 'cuoi': 'ban_rot', 'chi': 'bat_ngo', 'mung': 'thang'}[a or 'vui'])
    s.cam(ts, 'rong' if s.r.random() < .5 else 'truoc')
    s.cam(min(te, ts + 1.2), 'can')


TOI_THIEU.update({'nhay:4': (1.6, 3.0), 'nhay:5': (1.6, 3.8), 'xu:gia': (1.2, 3.2)})
MO_DUN = {f.__name__: f for f in (bd, nhay, thanh, gach, bong, bua, cua, truot, bat, quai, dang, mua, xu, cau, gia, dich, rot, dien, den, hop, canh, ket)}
