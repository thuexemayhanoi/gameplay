"""Từ các mốc của Man dựng thành tệp cảnh: đường chạy, dáng, bạn chơi, máy quay, hạt, biển chữ."""
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from .khoi import *
from . import nhan_vat as nv, phan_ung as pu, chu_de as cd

FPS = 30
CHU = str(Path(__file__).resolve().parent.parent / 'chu/BalooStudio.ttf')
# máy quay: (mắt so với nhân vật, điểm nhìn so với nhân vật, góc mở). +z là hướng chạy, nhìn từ sau lưng thì +x nằm bên trái.
MAY = {'ben_hop': ((-2.9, 1.9, 2.9), (.15, 1.15, .75), 52), 'sau': ((-.55, 2.75, -4.5), (0, 1.15, 2.4), 54), 'sau_cao': ((.2, 3.7, -5.4), (0, .9, 2.4), 54), 'truoc': ((.9, 1.55, 3.9), (0, 1.25, 0), 46), 'can': ((.42, 1.50, 2.5), (0, 1.36, 0), 42),
       'ngang': ((-3.5, 1.9, 3.1), (0, 1.25, .5), 48), 'ngang_trai': ((2.9, 2.3, 3.7), (-1.3, 1.0, -.6), 54), 'duoi': ((.7, 2.15, 5.0), (0, 1.45, -3), 52), 'duoi_thap': ((1.5, .55, 4.8), (0, 1.7, 0), 54),
       'rong': ((-1.6, 2.2, 5.4), (0, 1.9, 0), 52), 'chao': ((.45, 1.55, 3.7), (0, 1.38, 0), 42), 'bay': ((-3.9, 2.0, 3.6), (0, 2.1, .4), 52), 'bay_truoc': ((1.0, 1.9, 4.9), (0, 2.0, 0), 52), 'roi': ((1.3, 2.7, 2.9), (0, .8, 0), 56)}


def anh_chu(chu, nen, w=640, h=160, m='#ffffff', vien=True):
    a = Image.new('RGB', (w, h), nen)
    d = ImageDraw.Draw(a)
    if vien:
        d.rounded_rectangle((8, 8, w - 9, h - 9), 26, outline=m, width=7)
    co = int(h * .74)
    while ImageDraw.Draw(a).textlength(chu, font=ImageFont.truetype(CHU, co)) > w * .86:
        co -= 3
    d.text((w / 2, h / 2 + co * .04), chu, font=ImageFont.truetype(CHU, co), fill=m, anchor='mm')
    return np.asarray(a)


def duong_chay(khoa, n, an_toan=False):
    """Mốc -> vị trí (n,3), kiểu (n,), tiến độ trong mốc (n,). an_toan: bỏ đoạn rớt, dùng cho bạn chơi."""
    if an_toan:
        ks, bo = [], False
        for q in khoa:
            if q[4] in ('hoang', 'vang'):
                bo = True
            if not bo or q[4] == 'hut':
                ks.append(q)
                bo = False
            elif bo and q[4] in ('chay', 'dung') and q[2] > -1e3 and ks and abs(q[2] - ks[-1][2]) < .3:
                ks.append(q)
                bo = False
        khoa = ks
    t = np.arange(n) / FPS
    P, K, U = np.zeros((n, 3)), np.full(n, 'dung', object), np.zeros(n)
    for a, b in zip(khoa, khoa[1:] + [[n / FPS + 1, *khoa[-1][1:4], 'dung', {}]]):
        i = (t >= a[0]) & (t < b[0])
        if not i.any():
            continue
        u = (t[i] - a[0]) / max(1e-6, b[0] - a[0])
        A, B, k = np.array(a[1:4], float), np.array(b[1:4], float), b[4]
        o = b[5] if len(b) > 5 else {}
        if k == 'hut':
            P[i] = A
        else:
            P[i] = A + (B - A) * u[:, None]
        if k in ('nhay', 'vang'):
            P[i, 1] += 4 * o.get('h', 1) * u * (1 - u)
        elif k == 'roi':
            P[i, 1] = A[1] + (B[1] - A[1]) * u ** 2
        K[i], U[i] = k, u
    return P, K, U


NHOM = {'chay': 'chay', 'hut_chan': 'chay', 'nhay': 'nhay', 'dung': 'dung', 'hut': 'dung', 'hoang': 'roi', 'roi': 'roi', 'vang': 'roi', 'truot': 'truot', 'bay': 'bay'}


def dang_theo(P, K, U, the, t, k0=0.):
    """Trộn dáng theo trạng thái từng khung, mỗi lần đổi dáng có 5 khung chuyển tiếp."""
    n = len(t)
    tt = np.array([NHOM.get(k, 'dung') for k in K], object)
    for a, b, ten in the:
        i = (t >= a) & (t < b)
        tt[i & (tt == 'chay') if ten == 'so' else i & (tt != 'roi')] = ten
    v = np.linalg.norm(np.diff(P[:, [0, 2]], axis=0, prepend=P[:1, [0, 2]]), axis=1)
    ph = np.cumsum(np.minimum(v, .5)) * 2.5 + k0
    ra, tong = {}, 0
    for ten in set(tt):
        w = muot((tt == ten).astype(float), 5)
        d = nv.dang_chay(ph, ten == 'so') if ten in ('chay', 'so') else nv.dang_nhay(U) if ten == 'nhay' else nv.dang_dung(t, k0) if ten == 'dung' else nv.dang_khac(ten, t, k0)
        for k, x in d.items():
            x = w * np.broadcast_to(x, (n,)) if k == 'y' else np.stack([np.broadcast_to(q, (n,)) for q in x], 1) * w[:, None]
            ra[k] = ra.get(k, 0) + x
        tong += w
    return {k: x if k == 'y' else tuple(x.T) for k, x in ra.items()}, tt, ph


def may_quay(may, P, t, rung):
    n = len(t)
    cam = np.zeros((n, 16), np.float32)
    may = sorted(may, key=lambda m: m[0])
    L = P.copy()
    dau = [max(0, int(np.ceil(a * FPS - 1e-6))) for a, *_ in may] + [n]      # làm tròn lên như mốc vị trí, nếu không thì cắt cảnh sớm một khung
    cho = [None] * n
    for (a, k, o), i, j in zip(may, dau, dau[1:]):
        for f in range(i, min(j, n)):
            cho[f] = (k, i)
    ax, ay = 1 - np.exp(-1 / FPS / .10), 1 - np.exp(-1 / FPS / .22)
    q = None
    for f in range(n):
        k, i0 = cho[f] or ('chao', 0)
        if f == i0 or q is None:
            q = P[min(f + 2, n - 1)].copy()
            goc = q.copy()
        v = P[f] - P[f - 1] if f > i0 else 0
        q = q + (P[f] - q) * np.array([ax, ay, ax]) + np.array([0, 0, 1]) * (v if np.isscalar(v) else v[2]) * (1 - ax) * .8
        e, g, fov = MAY[k]
        xa = .09 * np.hypot(e[0], e[2])                    # máy theo trễ cho êm, nhưng cận cảnh không được để nhân vật chạy ngang ra khỏi khung
        q[0] = P[f, 0] + xa * np.tanh((q[0] - P[f, 0]) / xa)
        L[f] = q
        u = (f - i0) / FPS
        if k == 'roi':
            eye, tgt = goc + np.array(e), q + np.array(g)
        else:
            day = 1 - .035 * min(u, 3) if k in ('can', 'chao', 'truoc') else 1
            eye, tgt = q + np.array(e) * [day, 1, day], q + np.array(g)
        r = sum(m * np.exp(-5.5 * (t[f] - a)) for a, m in rung if 0 <= t[f] - a < 1)
        eye = eye + r * .16 * np.array([np.sin(t[f] * 71), np.sin(t[f] * 83 + 1), 0])
        cam[f, 0:3], cam[f, 3:6], cam[f, 6], cam[f, 7] = eye, tgt + r * .10 * np.array([np.sin(t[f] * 77 + 2), np.sin(t[f] * 91), 0]), fov, r * .02 * np.sin(t[f] * 63)
    cam[:, 8:11] = P + np.array([0, 0, 2.5])
    cam[:, 11] = t
    return cam


def dung(m, n, bo, su_kien_mat, tep, W=1080, H=1232, seed=1):
    """m: Man đã chạy hết kịch bản; su_kien_mat: kết quả pu.dien cho MC khối. Trả dữ liệu phụ cho âm thanh, chữ và QA."""
    t = np.arange(n) / FPS
    C = Canh(W, H, n, m.cd['mt'])
    r = np.random.default_rng(seed)
    F, kenh, _, _ = su_kien_mat
    P, K, U = duong_chay(m.khoa, n)
    Pa, Ka, Ua = duong_chay(m.khoa, n, True)
    # ---- MC khối ----
    def huong(P, K):
        v = np.gradient(muot(P, 7), axis=0) * FPS
        g = np.where(np.hypot(v[:, 0], v[:, 2]) > .8, np.arctan2(v[:, 0], np.maximum(v[:, 2], .3)), 0) * .75
        return muot(g, 9)
    d, tt, ph = dang_theo(P, K, U, m.the, t)
    nga = np.where(K == 'vang', -2 * np.pi * U, np.where(K == 'roi', .5 * np.sin(t * 5), 0.))
    tro = {k: kenh[k] for k in ('cui', 'xoay', 'ngha', 'than', 'nghieng_than', 'nhun', 'tho')}
    tro['cui'] = tro['cui'] - .10 * (K == 'bay') + kenh['rungy'] * .05
    x, dau = nv.dung_xuong(nv.mc(bo), P, huong(P, K), d, tro, nga=nga)
    C.mat.append(F)
    C.them_dong(nv.gan_mat(x, 0))
    nguoi = [(P, np.ones(n, bool))]
    # ---- bạn chơi: đi theo đường an toàn, lệch thời gian, biết lùi khỏi bẫy ----
    hep = np.full(n, .98)
    for a, b, w in m.hep:
        hep[(t >= a) & (t < b)] = np.minimum(hep[(t >= a) & (t < b)], w)
    hep = muot(hep, 13)
    phu = {}
    # mỗi góc máy có chỗ đứng riêng cho hai bạn để không ai che ống kính; chỉ đổi chỗ đúng lúc cắt cảnh
    cho = {'sau': (14, 6), 'sau_cao': (14, 6), 'ngang': (9, -14), 'duoi': (-4, -6), 'roi': (-6, -6), 'bay': (8, -12), 'rong': (-5, -8), 'ben_hop': (4, -8)}
    may = sorted(m.may, key=lambda q: q[0])
    goc_may = np.array([([k for a, k, _ in may if a <= x + .001] or ['chao'])[-1] for x in t], object)
    for j, (ai, ben) in enumerate((('bi', 1), ('teo', -1))):
        tre = np.array([cho.get(k, (-7, -14))[j] for k in goc_may])
        i = np.clip(np.arange(n) + tre, 0, n - 1)
        Q, KQ, UQ = Pa[i].copy(), Ka[i].copy(), Ua[i].copy()
        dz = np.zeros(n)
        for q, a, b, z in m.lui:
            if q in (None, ai):
                dz[(t >= a) & (t < b)] = z
        Q[:, 2] += muot(dz, 11)
        Q[:, 0] += ben * hep * (1 + .08 * np.sin(t * 1.3 + j))
        co = np.ones(n)
        K2 = KQ.copy()
        sk = [dict(t=e['t'] + .1 * j, loai=e['loai'], manh=.9) for e in m.sk if e['loai'] in ('bat_dau', 'bi_duoi', 'suyt', 'thang', 'dich_gia', 'bay_len', 'bat_ngo', 'dung_yen')]
        sk += [dict(t=e['t'] + .5, loai='ban_rot') for e in m.sk if e['loai'] in ('rot', 'bi_danh')]
        for q, a, v, _ in m.loai_ra:
            if q != ai:
                continue
            f0 = int(a * FPS)
            ve = min([x for x in m.moc_vao if x > a + 1.3] + [n / FPS + 9]) + .35
            f1, f2 = min(n, f0 + int(1.6 * FPS)), min(n, int(ve * FPS))
            u = (np.arange(f0, f1) - f0)[:, None] / FPS
            goc = Q[min(f0, n - 1)].copy()
            Q[f0:f1] = goc + v * u + np.array([0, -7.5, 0]) * u ** 2
            K2[f0:f1] = 'roi'
            co[f1:f2] = 0
            sk.append(dict(t=a, loai='rot'))
            if f2 < n:
                m.hat.append((ve, 'khoi', Q[f2].copy()))
        dq, _, _ = dang_theo(Q, K2, UQ, [x for x in m.the if x[2] != 'buon'] + [(a, b, 'cuoi_om') for a, b in m.im], t + .1 * j, 1.3 * (j + 1))
        Fq, kq, _, _ = pu.dien(sk, [], [], n, seed * 7 + j, None, (.12, .05, .02), 0)
        ng = np.where(K2 == 'roi', 7 * np.maximum(0, np.cumsum(K2 == 'roi') / FPS % 1.6), 0)
        y, dq2 = nv.dung_xuong(nv.ban(ai), Q, huong(Q, K2), dq, {k: kq[k] for k in tro}, nga=ng)
        y[..., 12:16] *= (co > 0)[:, None, None]
        C.mat.append(Fq)
        C.them_dong(nv.gan_mat(y, j + 1))
        nguoi.append((Q, co > 0))
        phu[ai] = Q
    for a, b, k in m.bam:
        i, j = int(a * FPS), min(n, int(b * FPS) + 1)
        for q, hien in nguoi:
            C.them_dong(dat_nhom(k, q[i:j] + [0, .1, 0], quay(.10 * np.sin(t[i:j] * 3), 0, .08 * np.sin(t[i:j] * 2.3)), hien[i:j].astype(float)), i)
    # ---- chất lỏng ----
    nen = np.interp(t, [k[0] for k in m.khoa if k[4] not in ('roi', 'hoang', 'vang')], [k[2] for k in m.khoa if k[4] not in ('roi', 'hoang', 'vang')])
    muc = np.array([nen[max(0, f - 20):min(n, f + 200)].min() for f in range(n)]) - 3.0
    for a, b in m.nang:
        muc += np.interp(t, [a - .1, b, b + 2.6, b + 4.2], [0, 2.15, 2.15, 0])
    muc = muot(muc, 31)
    L = np.tile(khoi(HOP, (0, 0, 0), (260, .05, 260), '#ffffff', LONG), (n, 1))
    L[:, 7], L[:, 11], L[:, 3] = muc - .05, P[:, 2], 0
    C.them_dong(L)
    # ---- khối tĩnh, vật động, biển chữ ----
    C.them(*m.tinh)
    zm = P[:, 2].max()
    zs, yi = np.unique(np.round(P[:, 2], 1), return_index=True)
    ysan = lambda z: float(np.interp(z, zs, muot(nen, 61)[yi]))
    z = -14.
    while z < zm + 70:
        for s in (1, -1):
            f = m.cd['do'][r.integers(len(m.cd['do']))]
            g, co = f(r), r.uniform(.85, 1.35)
            be = float((np.hypot(g[:, 3], g[:, 11]) + np.maximum(g[:, 12], g[:, 14])).max()) * co      # mép trong luôn cách đường chạy
            C.them(dat_nhom(g, (s * (4.4 + be + r.uniform(0, 2.6)), ysan(z) - 1.9 + r.uniform(-.5, 1.0), z + r.uniform(-1, 1)), quay(0, r.uniform(-.6, .6)), co))
            if r.random() < .6:
                f = m.cd['do'][r.integers(len(m.cd['do']))]
                C.them(dat_nhom(f(r), (s * r.uniform(14, 30), ysan(z) - 2.4 + r.uniform(-.5, 2.5), z), quay(0, r.uniform(0, 6)), r.uniform(1.6, 3)))
        z += r.uniform(3.2, 5.0)
    for a, b, f in m.dong:
        i, j = max(0, int(a * FPS)), min(n, int(b * FPS) + 1)
        if j > i:
            C.them_dong(f(t[i:j]), i)
    for chu, nen_, p, s in m.bang_chu:
        w = int(200 * s[0])
        C.them(khoi(HOP, p, s, '#ffffff', BANG, .03, ex=(C.them_anh(anh_chu(chu, nen_, max(160, w), max(64, int(200 * s[1])))), 1)))
    # ---- xu ----
    xu = khoi(TRU, (0, 0, 0), (.30, .055, .30), '#ffc62e', KIMLOAI, R=quay(np.pi / 2))
    xu2 = khoi(TRU, (0, 0, 0), (.19, .068, .19), '#ffe27a', KIMLOAI, R=quay(np.pi / 2))
    for a, p in m.xu:
        i, j = max(0, int((a - 7) * FPS)), min(n, int(a * FPS) + 1)
        C.them_dong(dat_nhom(np.stack([xu, xu2]), np.stack([0 * t[i:j] + p[0], p[1] + .08 * np.sin(t[i:j] * 4 + p[2]), 0 * t[i:j] + p[2]], 1), quay(0, t[i:j] * 4 + p[2], 0)), i)
        m.hat.append((a, 'xu', np.array(p)))
    # ---- hạt ----
    def dot(a, k, p):
        f0 = int(a * FPS)
        if k == 'phao':
            q = 80
            v, mm = np.stack([r.uniform(-3.2, 3.2, q), r.uniform(.5, 4.5, q), r.uniform(-2, 2, q)], 1), [mau(c) for c in ('#ff4d6d', '#ffb020', '#ffe14a', '#3ddc84', '#33b6ff', '#9b6bff')]
            g = r.uniform(-9, 9, (q, 3))
            L = np.arange(min(n - f0, int(2.8 * FPS)))
            if len(L):
                u = L / FPS
                ks = []
                for i in range(q):
                    vt = p + np.stack([v[i, 0] * (1 - np.exp(-1.6 * u)) / 1.1, v[i, 1] * u - 2.6 * u * u * .75, v[i, 2] * (1 - np.exp(-1.6 * u)) / 1.1], 1)
                    ks.append(khoi(HOP, vt, (.07, .045, .008), mm[i % 6], NHUA, 0, quay(g[i, 0] * u, g[i, 1] * u, g[i, 2] * u)))
                C.them_dong(np.stack(ks, 1), f0)
            return
        q, song, c, kieu, co, dam = {'bui': (7, .45, '#ffffff', 3, .26, .5), 'khoi': (16, .7, '#ffffff', 3, .5, .8), 'sao': (16, .8, '#ffe27a', 2, .22, 1), 'xu': (8, .45, '#ffe27a', 2, .18, 1), 'tia': (22, .5, '#9ae8ff', 2, .25, 1.2)}[k]
        g, e = r.uniform(0, 2 * np.pi, q), r.uniform(.5, 1.2, q)
        for i in range(int(song * FPS)):
            u = i / FPS / song
            h = np.zeros((q, 10), np.float32)
            rr = {'bui': .75, 'khoi': 1.1, 'sao': 1.9, 'xu': .8, 'tia': 1.5}[k] * (1 - (1 - u) ** 2) * e
            h[:, 0], h[:, 2] = p[0] + np.cos(g) * rr, p[2] + np.sin(g) * rr * .7
            h[:, 1] = p[1] + {'bui': .12 + .25 * u, 'khoi': .8 + .9 * np.sin(g * 3) * u + .4 * u}.get(k, .2 + 1.2 * np.sin(g * 2.3) * u - .8 * u * u)
            h[:, 3] = co * e * (.6 + .8 * u if kieu == 3 else 1 - u)
            h[:, 4:7] = mau(c)
            h[:, 7], h[:, 8], h[:, 9] = dam * (1 - u), kieu, g + u * 3
            C.them_hat(f0 + i, h)
    for a, k, p in m.hat:
        dot(a, k, np.asarray(p, float))
    for f in np.nonzero(np.diff(np.floor(ph / np.pi)) > 0)[0]:
        if tt[f] in ('chay', 'so') and f % 2:
            dot(t[f], 'bui', P[f] + [0, 0, -.15])
    c, co, tr, kieu = m.cd['hat']
    q = 46
    b0 = r.uniform(0, 1, (q, 3)) * [22, 9, 24]
    for f in range(n):
        h = np.zeros((q, 10), np.float32)
        o = P[f] + [-11, muc[f] - P[f, 1] + .2, -7]
        o[1] = muc[f] + .2
        h[:, :3] = o + (b0 + np.stack([.4 * np.sin(t[f] + b0[:, 1]), tr * t[f] * (1 + .3 * np.sin(b0[:, 0])), 0 * b0[:, 0]], 1) - o) % [22, 9, 24]
        h[:, 3], h[:, 4:7], h[:, 7], h[:, 8] = co * (1 + .5 * np.sin(b0[:, 2])), mau(c), .55 + .35 * np.sin(t[f] * 3 + b0[:, 0]), kieu
        C.them_hat(f, h)
    cam = may_quay(m.may, P, t, m.rung)
    cam[:, 12] = muc
    for a, d_, gi in m.loe:
        cam[:, 13] = np.maximum(cam[:, 13], np.where(t >= a - .04, d_ * np.exp(-np.maximum(0, t - a) / gi * 2.5), 0) * (t < a + 1.2))
    for a, b in m.im:
        cam[:, 14] = np.maximum(cam[:, 14], np.interp(t, [b - .35, b - .05, b + .05], [0, .55, 0]))
    C.ghi(tep, cam)
    buoc = [float(t[f]) for f in np.nonzero(np.diff(np.floor(ph / np.pi)) > 0)[0] if tt[f] in ('chay', 'so', 'thang_bang')]
    return dict(P=P, kieu=tt, buoc=buoc, zmax=float(zm), cam=cam, dau=dau, ti_le=W / H)
