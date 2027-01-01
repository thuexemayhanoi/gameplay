"""Cảnh bàn stream: MC khối ngồi gõ phím, rê chuột, nhìn màn hình hoặc nhìn người xem. Dùng cho góc phản ứng, khung MC khối và skill character-motion."""
import numpy as np
from .khoi import *
from . import nhan_vat as nv
from .phan_ung import lo_xo, FPS

Z0 = .0
BAN_Y = .70
# phím: tên -> (x, z). Người ngồi nhìn về +z, tay trái của nhân vật ở +x
PHIM = {'W': (.20, .345), 'A': (.265, .41), 'S': (.20, .41), 'D': (.135, .41), 'E': (.135, .345), 'SPACE': (.07, .475)}
CHUOT = (-.37, .40)


def _xuong(A, B, r, m, vl=NHUA, bo=.05, dai=0.):
    """Khối dọc theo đoạn A->B từng khung."""
    d = B - A
    L = np.linalg.norm(d, axis=1, keepdims=True)
    y = -d / np.maximum(L, 1e-6)
    x = np.cross(y, np.tile([0, 0, 1.0], (len(A), 1)))
    x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-6)
    R = np.stack([x, y, np.cross(x, y)], -1)
    k = khoi(HOP, (A + B) / 2, (r, .1, r), m, vl, bo, R)
    k[:, 13] = L[:, 0] / 2 + dai
    return k


def _ik(S, H, a, b, ra):
    """Khuỷu tay: hai đoạn dài a, b; ra là hướng khuỷu bè ra."""
    d = H - S
    L = np.clip(np.linalg.norm(d, axis=1, keepdims=True), .05, (a + b) * .995)
    u = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
    H = S + u * L
    x = (a * a - b * b + L * L) / (2 * L)
    h = np.sqrt(np.maximum(0, a * a - x * x))
    p = ra - u * np.sum(ra * u, 1, keepdims=True)
    p /= np.maximum(np.linalg.norm(p, axis=1, keepdims=True), 1e-6)
    return S + u * x + p * h, H


def phong(C, mau_chinh, trong=False):
    """Đồ đạc đứng yên: bàn, ghế, màn hình, kệ, đèn. trong=True thì bỏ hết phông để tách nền."""
    k = []
    if not trong:
        t = lambda *a, **q: k.append(khoi(*a, **q))
        t(HOP, (0, 1.6, -1.9), (4.2, 2.4, .1), '#4a3a58', r=.02)
        t(HOP, (0, -.9, 0), (5, .9, 3), '#6a5a78', r=.02)
        for x0 in (1.75, -2.0):
            for j in range(3):
                t(HOP, (x0, 1.05 + .62 * j, -1.62), (.85, .03, .22), '#8a6450', r=.01)
                t(HOP, (x0, 1.01 + .62 * j, -1.43), (.84, .012, .015), '#ffcf8a', SANG, .005, ex=(1.1, 0))
        r = np.random.default_rng(5)
        for x0 in (1.75, -2.0):
            for j in range(3):
                for i in range(4):
                    x, y, m = x0 - .62 + .41 * i, 1.08 + .62 * j, ['#ff8fb3', '#8fd0ff', '#ffd76a', '#b59cff', '#8fe0b8'][r.integers(5)]
                    c = r.integers(4)
                    if c == 0:
                        t(CAU, (x, y + .13, -1.6), (.11, .13, .10), m), t(CAU, (x, y + .33, -1.6), (.10,) * 3, m), t(CAU, (x + .07, y + .42, -1.6), (.04,) * 3, m), t(CAU, (x - .07, y + .42, -1.6), (.04,) * 3, m)
                    elif c == 1:
                        for q in range(3):
                            t(HOP, (x - .07 + .07 * q, y + .17, -1.6), (.028, .17, .11), ['#ff8fb3', '#8fd0ff', '#ffd76a', '#b59cff'][r.integers(4)], r=.01)
                    elif c == 2:
                        t(TRU, (x, y + .09, -1.6), (.08, .09, .08), '#ffffff'), t(CAU, (x, y + .25, -1.6), (.13, .11, .12), '#6fcf7a')
                    else:
                        t(HOP, (x, y + .14, -1.6), (.12, .12, .11), m, r=.04)
        t(HOP, (-.0, 1.62, -1.78), (.62, .012, .012), '#ff8fd0', SANG, .005, ex=(1.3, 0))
    # ghế
    k += [khoi(HOP, (0, .98, -.30), (.36, .62, .09), '#2b2735', NHUA, .08), khoi(HOP, (0, .98, -.215), (.24, .52, .02), mau_chinh, VAI, .02), khoi(HOP, (0, .44, 0), (.38, .07, .30), '#2b2735', NHUA, .05)]
    k += [khoi(HOP, (.40 * s, .74, -.05), (.05, .03, .20), '#2b2735', NHUA, .025) for s in (1, -1)]
    # bàn, bàn phím, lót chuột, micro
    k += [khoi(HOP, (0, BAN_Y - .05, .62), (1.55, .05, .42), '#f2e6ee', NHUA, .03), khoi(HOP, (CHUOT[0], BAN_Y + .005, .42), (.20, .008, .15), mau_chinh, VAI, .006), khoi(HOP, (.10, BAN_Y + .015, .42), (.235, .018, .125), '#ffffff', NHUA, .012)]
    r = np.random.default_rng(2)
    for i in range(8):
        for j in range(3):
            x, z = .31 - .0615 * i, .345 + .065 * j
            if not any(abs(x - p[0]) < .032 and abs(z - p[1]) < .03 for p in PHIM.values()):
                k.append(khoi(HOP, (x, BAN_Y + .040, z), (.026, .012, .026), ['#ffe3ee', '#ffffff', '#e6eeff'][r.integers(3)], NHUA, .008))
    k += [khoi(TRU, (.78, BAN_Y + .02, .55), (.11, .02, .11), '#2b2735'), khoi(TRU, (.78, BAN_Y + .22, .55), (.018, .22, .018), '#2b2735'), khoi(TRU, (.70, BAN_Y + .46, .50), (.075, .12, .075), '#3a3548', NHUA, R=quay(0, 0, .5)), khoi(XUYEN, (.66, BAN_Y + .41, .50), (.085, .06, .085), mau_chinh, SANG, R=quay(0, 0, .5), ex=(.5, 0))]
    C.them(*k)


def dung(tep, n, bo, F, K, phim, chuot_x, W, H, may='goc', cu_chi=None, nhin_cam=None, trong=False, nen=('#8fb6ff', '#ffd3e8'), ne=None, anh_sang=None):
    """phim: [(t, tên, giữ)]; chuot_x (n,) -1..1; cu_chi {'mung','om_ma','nhun','vay'}: (n,) trọng số; nhin_cam (n,) 0..1: 0 nhìn màn hình, 1 nhìn người xem; ne (n,) né sang trái nhân vật là +.

    Trả số đo để QA: khoảng cách tay tới chuột/phím, vị trí đầu, vai.
    """
    t = np.arange(n) / FPS
    b = nv.BO_DO[bo]
    mt = np.zeros(64, np.float32)
    for i, h in ((0, nen[0]), (3, nen[1]), (6, nen[1]), (9, nen[1]), (18, '#b4aec4')):
        mt[i:i + 3] = mau(h)
    v = np.array([.45, .85, .75])
    mt[12:15], mt[15:18], mt[30:38] = mau('#fff0dc') * 1.0, v / np.linalg.norm(v), (60, 200, 0, 0, 0, 0, 1, .45)
    mt[38] = float(trong)                             # nền trong suốt: máy dựng in RGBA
    C = Canh(W, H, n, mt)
    phong(C, b['no'] if bo != '01' else '#ff8fb3', trong)
    cu, z = cu_chi or {}, np.zeros(n)
    lay = lambda k: lo_xo(np.asarray(cu.get(k, z), float)[:, None], 1.9, .85)[:, 0]
    mung, om, nhun, vay = (np.clip(lay(k), 0, 1.1) for k in ('mung', 'om_ma', 'nhun', 'vay'))
    ne = z if ne is None else lo_xo(np.asarray(ne, float)[:, None], 2.3, .62)[:, 0]
    cam_ = z if nhin_cam is None else lo_xo(np.asarray(nhin_cam, float)[:, None], 1.7, .9)[:, 0]
    # thân và đầu: màn hình nằm chếch bên phải nhân vật, người xem ở chính diện
    dang = dict(hong=(z, z, -ne * .10), than=(.05 + K['than'] * .8 + .012 * K['tho'], -.10 * (1 - cam_) + .10 * ne, -ne * .46 - .25 * K['nghieng_than'] + .03 * K['rungy']),
                dau=(.03 * (1 - cam_), -.34 * (1 - cam_) + .10 * cam_, ne * .16))
    tro = dict(cui=K['cui'] + .05 * K['rungy'], xoay=K['xoay'], ngha=K['ngha'], nhun=K['nhun'] + .9 * nhun + .55 * np.abs(K['rungy']) + .5 * np.clip(np.abs(ne), 0, 1), tho=K['tho'])
    pos = np.stack([ne * .05, z + .012 * K['tho'] * .3 - .0 * mung, z - .02], 1)
    L = [q for q in nv.mc(bo) if q[0] not in ('vaiT', 'vaiP', 'khuyuT', 'khuyuP', 'chanT', 'chanP', 'goiT', 'goiP')]
    L += [(c, khoi(HOP, (0, 0, .17), (.095, .09, .22), '#f4d3bd', VAI, .05)) for c in ('chanT', 'chanP')]
    x, dau = nv.dung_xuong(L, pos, z, dang, tro)
    F = F.copy()
    F[:, 11] = np.clip(F[:, 11] - 1.1 * (1 - cam_) * .6, -1.4, 1.4)
    F[:, 12] = F[:, 12] - .55 * (1 - cam_)
    C.mat.append(F)
    C.them_dong(nv.gan_mat(x, 0))
    # vai theo đúng thân vừa dựng: dựng lại khung thân
    R0 = quay(*dang['hong'])
    Rt = R0 @ quay(dang['than'][0] + 0 * t, dang['than'][1], dang['than'][2])
    goc = pos + np.stack([z, z + .54, z], 1)
    vai = {s: goc + np.einsum('nij,nj->ni', Rt, np.stack([z + .27 * s, .43 + .055 * tro['nhun'] + .006 * K['tho'], z], 1)) for s in (1, -1)}
    # phím và chuột
    nhan = {k: np.zeros(n) for k in PHIM}
    click = np.zeros(n)
    for a, k, giu in phim:
        g = np.interp(t, [a - .05, a, a + max(.04, giu), a + max(.04, giu) + .07], [0, 1, 1, 0])
        if k in nhan:
            nhan[k] = np.maximum(nhan[k], g)
        elif k == 'CLICK':
            click = np.maximum(click, g)
    for k, (px, pz) in PHIM.items():
        q = khoi(HOP, np.stack([z + px, BAN_Y + .042 - .016 * nhan[k], z + pz], 1), ((.030 if k != 'SPACE' else .095), .013, .028), b['no'] if bo != '01' else '#ff8fb3', NHUA, .008)
        q[:, 16:19] = q[:, 16:19] * (1 - nhan[k][:, None]) + mau('#ffe14a') * nhan[k][:, None]
        C.them_dong(q)
    cx = lo_xo((np.clip(chuot_x, -1, 1) * .085)[:, None], 3.2, .8)[:, 0] + .006 * np.sin(t * 2.7) + .004 * np.sin(t * 6.1) + np.where(ne > 0, .20, .08) * np.clip(ne, -1, 1)      # né thì tay kéo chuột theo
    cz = .022 * np.sin(t * 1.9 + .6) + .018 * np.sin(t * 3.7) * np.clip(np.abs(np.gradient(cx)) * 200, .2, 1) - .07 * np.clip(ne, 0, 1)
    chuot = np.stack([CHUOT[0] + cx, z + BAN_Y + .035, CHUOT[1] + cz], 1)
    C.them_dong(khoi(HOP, chuot, (.040, .026, .062), '#2b2735', NHUA, .024))
    C.them_dong(khoi(HOP, chuot + [0, .022, .03], (.008, .008, .018), b['no'] if bo != '01' else '#ff8fb3', SANG, .004, ex=(.6, 0)))
    # bàn tay: nghỉ trên phím/chuột, rời ra khi có cử chỉ
    nha = np.clip(mung + om + vay + .85 * nhun, 0, 1)[:, None]
    do = {}
    for s in (1, -1):
        nghi = np.stack([.195 + .10 * np.clip(ne, -1.2, .3), z + BAN_Y + .088, z + .335], 1) if s > 0 else chuot + [.0, .050, -.035]
        mg = np.stack([s * (.42 + .03 * np.sin(t * 9 + s)), 1.42 + .07 * np.sin(t * 11 + s), z + .12], 1)
        oo = dau + np.stack([z + s * .33, z - .17, z + .24], 1)
        nn = np.stack([z + s * .50, z + .98, z + .20], 1)
        vv = np.stack([z + s * .46, 1.36 + 0 * t, z + .18], 1) + np.stack([.09 * np.sin(t * 11), .02 * np.sin(t * 22), z], 1)
        w = np.stack([mung, om, .85 * nhun, vay * (s < 0)], 1)
        tong = np.maximum(w.sum(1, keepdims=True), 1e-6)
        dich = (w[:, 0:1] * mg + w[:, 1:2] * oo + w[:, 2:3] * nn + w[:, 3:4] * vv) / tong
        g = np.clip(tong, 0, 1) * (w.sum(1, keepdims=True) > 1e-4)
        ban = nghi * (1 - g) + dich * g
        ban[:, 1] += .16 * (g * (1 - g))[:, 0]
        khuyu, ban = _ik(vai[s], ban, .290, .298, np.tile([s * .8, -.75, -.25], (n, 1)))
        C.them_dong(_xuong(vai[s], khuyu, .078, b['tay'], VAI, .06, .03))
        C.them_dong(_xuong(khuyu, ban, .060, nv.DA if bo in ('01', '02', '03', '05', '08', '10', '07') else b['tay'], NHUA if bo in ('01', '02', '03', '05', '07', '08', '10') else VAI, .05, .01))
        # bàn tay và ngón: nằm úp khi chạm bàn, dựng lên khi giơ
        up = g[:, 0]
        Rb = quay(-1.25 * up, s * .25 * up, -s * .12 * (1 - up))
        C.them_dong(khoi(HOP, ban, (.060, .030, .060), nv.DA, NHUA, .028, Rb))
        ngon = [('D', -.040), ('W', -.013), ('A', .016), ('A', .042)] if s > 0 else [(None, -.036), ('CLICK', -.012), (None, .013), (None, .036)]
        for i, (k, dx) in enumerate(ngon):
            an = nhan[k] if k in nhan else click if k == 'CLICK' else .25 * np.abs(np.sin(t * 2.1 + i)) * .3
            if s > 0 and i == 1:
                an = np.maximum(an, nhan['S'])
            if s > 0 and i == 0:
                an = np.maximum(an, nhan['E'])
            goc_n = np.array([dx, .004, .058])
            rx = .42 * (1 - up) - .10 + .30 * an * (1 - up) - .12 * (1 - an) * (1 - up)
            Rn = Rb @ quay(rx, 0, 0)
            p = ban + np.einsum('nij,j->ni', Rb, goc_n) + np.einsum('nij,j->ni', Rn, np.array([0, 0, .034 - .004 * abs(i - 1.3)]))
            C.them_dong(khoi(HOP, p, (.0125, .0135, .038 - .003 * abs(i - 1.3)), nv.DA, NHUA, .012, Rn))
        an = nhan['SPACE'] if s > 0 else z
        pc = ban + np.einsum('nij,nj->ni', Rb, np.stack([z - s * .066, -.006 - .010 * an, z + .030], 1))
        C.them_dong(khoi(HOP, pc, (.015, .014, .036), nv.DA, NHUA, .012, Rb @ quay(.25 * an, -s * .55, 0)))
        do[s] = dict(ban=ban, nghi=nghi, roi=g[:, 0], khuyu=khuyu)
    cam = np.zeros((n, 16), np.float32)
    m = {'goc': ((.10, 1.72, 2.25), (0, 1.16, .05), 33), 'rong': ((.16, 1.66, 2.80), (0, 1.24, 0), 33.5), 'demo': ((.12, 1.68, 2.80), (0, 1.22, 0), 35)}[may]
    cam[:, 0:3], cam[:, 3:6], cam[:, 6], cam[:, 8:11], cam[:, 11], cam[:, 12] = m[0], m[1], m[2], (0, .9, 0), t, -50
    if anh_sang is not None:
        cam[:, 13] = np.clip(anh_sang, 0, .5)
    C.ghi(tep, cam)
    return dict(dau=dau, vai=vai, tay=do, chuot=chuot, nhan=nhan, click=click, ne=ne, cam=cam_)
