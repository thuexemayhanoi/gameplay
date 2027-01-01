"""Nhân vật khối: dựng bộ phận, khung xương và dáng cho MC khối (10 bộ đồ), Bi, Tèo, Mít."""
import numpy as np
from .khoi import *
from .phan_ung import lo_xo

DEN = '#1d1820'
# 10 bộ theo thứ tự anh-mc/. ao, tay, vay (None là quần), no, kinh, vien, kieu cổ, tai nghe
BO_DO = {
    '01': dict(ten='Áo đen', ao='#2a2730', tay='#2a2730', vay='#2a2730', no='#1f1c24', kinh='#f0a63c', vien='#d8b25a', tai='#2c2a33'),
    '02': dict(ten='Áo cherry', ao='#f6f1ea', tay='#f08fb4', vay='#f08fb4', no='#2a2230', kinh='#ff8a6b', vien='#e0314a', tai='#f6d5df', phu='cherry'),
    '03': dict(ten='Áo len kem', ao='#f3e9d2', tay='#f3e9d2', vay='#1f6b4a', no='#4a2f26', kinh='#f0a63c', vien='#c43a3a', tai='#f6d5df', phu='nut'),
    '04': dict(ten='Áo lụa đỏ rượu', ao='#8e1f36', tay='#8e1f36', vay='#2a2730', no='#8e1f36', kinh='#d8385e', vien='#f0e3c8', tai='#f6e9df', phu='khan'),
    '05': dict(ten='Vest tweed hồng', ao='#f19cb7', tay='#fbf3f4', vay='#f19cb7', no='#2a2230', kinh='#ff74b0', vien='#fff6ee', tai='#f6d5df', phu='nut', cham=.35),
    '06': dict(ten='Sứ hoa lam', ao='#f4f6fb', tay='#dfe8fa', vay='#2f57b8', no='#2b4aa6', kinh='#4f8bff', vien='#2f57b8', tai='#f6e9df', phu='hoa', cham=.0),
    '07': dict(ten='Xanh ngọc', ao='#a9cfae', tay='#a9cfae', vay='#7db28a', no='#9cc7a2', kinh='#58c08f', vien='#f2f5e6', tai='#f6d5df', phu='hoa'),
    '08': dict(ten='Công chúa hồng đào', ao='#f5a3a3', tay='#f9c3bd', vay='#f7b3ae', no='#f28f95', kinh='#ff9a8a', vien='#fff1e4', tai='#f6d5df', phu='no', xoe=1.18, cham=.25),
    '09': dict(ten='Công chúa xanh trời', ao='#9ecbf2', tay='#dcecfb', vay='#a9d2f6', no='#8fc3f2', kinh='#5aaeff', vien='#fffaf0', tai='#f6d5df', phu='ngoc', xoe=1.22, cham=.25, mien=1),
    '10': dict(ten='Công chúa tử đằng', ao='#c0a0ea', tay='#d9c6f5', vay='#b995e6', no='#c9a8f0', kinh='#a56bff', vien='#f6ecff', tai='#f6d5df', phu='hoa', xoe=1.18, cham=.3),
}
DA = '#ffd9bd'
# khớp: tên -> (cha, vị trí so với cha)
KHOP = {'hong': (None, (0, .54, 0)), 'than': ('hong', (0, 0, 0)), 'dau': ('than', (0, .50, 0)),
        'vaiT': ('than', (.27, .43, 0)), 'vaiP': ('than', (-.27, .43, 0)), 'khuyuT': ('vaiT', (0, -.21, 0)), 'khuyuP': ('vaiP', (0, -.21, 0)),
        'chanT': ('hong', (.115, -.02, 0)), 'chanP': ('hong', (-.115, -.02, 0)), 'goiT': ('chanT', (0, -.25, 0)), 'goiP': ('chanP', (0, -.25, 0)),
        'duoi': ('dau', (0, .50, -.30)), 'no': ('dau', (0, .60, -.22)), 'tocT': ('dau', (.315, .44, .05)), 'tocP': ('dau', (-.315, .44, .05)), 'vay': ('hong', (0, .06, 0))}


def _co_ban(da, ao, tay, quan, giay, toc):
    """Các khối chung: [(khớp, khối)]."""
    L = [('dau', khoi(HOP, (0, .31, 0), (.33, .31, .30), da, MATVL, .13)),
         ('than', khoi(HOP, (0, .23, 0), (.205, .25, .135), ao, VAI, .07)),
         ('than', khoi(TRU, (0, .49, 0), (.075, .05, .075), da))]
    for s, v, k, c, g in ((1, 'vaiT', 'khuyuT', 'chanT', 'goiT'), (-1, 'vaiP', 'khuyuP', 'chanP', 'goiP')):
        L += [(v, khoi(HOP, (0, -.09, 0), (.082, .135, .082), tay, VAI, .06)), (k, khoi(HOP, (0, -.085, 0), (.070, .115, .070), da, NHUA, .055)),
              (k, khoi(HOP, (0, -.215, 0), (.078, .068, .078), da, NHUA, .06)), (k, khoi(HOP, (-.075 * s, -.19, .03), (.026, .045, .03), da, NHUA, .024)),
              (c, khoi(HOP, (0, -.11, 0), (.095, .15, .10), quan, VAI, .05)), (g, khoi(HOP, (0, -.09, 0), (.082, .13, .085), da if quan != ao else quan, NHUA, .05)),
              (g, khoi(HOP, (0, -.225, .035), (.098, .062, .145), giay, NHUA, .05))]
    return L


def mc(bo):
    """MC khối: tóc đen đuôi ngựa, kính màu, tai nghe, nơ; quần áo theo bộ đồ."""
    b = BO_DO[bo]
    L = _co_ban(DA, b['ao'], b['tay'], '#f4d3bd', '#f4f2f6', DEN)
    L[1] = ('than', khoi(HOP, (0, .23, 0), (.205, .25, .135), b['ao'], VAI, .07, ex=(b.get('cham', 0), 0)))
    xoe = b.get('xoe', 1)
    L.append(('vay', khoi(VAY, (0, -.10, 0), (.40 * xoe, .17, .38 * xoe), b['vay'], VAI, ex=(b.get('cham', 0), 0))))
    if xoe > 1:
        L.append(('vay', khoi(VAY, (0, -.02, 0), (.33 * xoe, .11, .31 * xoe), tuple(mau(b['vay']) * .75 + .25), VAI)))
    L.append(('hong', khoi(HOP, (0, .05, 0), (.215, .035, .145), b['vien'], VAI, .03)))
    T = lambda *a, **k: khoi(*a, m=DEN, vl=TOC, **k)
    L += [('dau', T(HOP, (0, .36, -.075), (.352, .305, .285), r=.15)), ('dau', T(HOP, (0, .585, .0), (.338, .075, .300), r=.07))]
    for x, d, g in ((-.270, .075, -.10), (-.160, .055, .18), (-.05, .040, .12), (.06, .046, -.14), (.17, .058, -.12), (.275, .080, .08)):
        L.append(('dau', T(HOP, (x, .60 - d, .288), (.064, d, .026), r=.024, R=quay(.06, 0, g))))
    L += [
          ('tocT', T(HOP, (.012, -.17, .175), (.046, .25, .070), r=.04)), ('tocT', T(NON, (.010, -.47, .175), (.046, .07, .066), R=quay(np.pi))), ('tocP', T(HOP, (-.012, -.17, .175), (.046, .25, .070), r=.04)), ('tocP', T(NON, (-.010, -.47, .175), (.046, .07, .066), R=quay(np.pi))),
          ('duoi', T(CAU, (0, .05, -.06), (.15, .14, .14))), ('duoi', T(HOP, (0, -.16, -.15), (.135, .22, .10), r=.09, R=quay(.22))),
          ('duoi', T(HOP, (0, -.44, -.19), (.110, .20, .085), r=.08, R=quay(.05))), ('duoi', T(NON, (0, -.70, -.19), (.10, .12, .08), R=quay(np.pi)))]
    for s in (1, -1):
        L += [('no', khoi(HOP, (.17 * s, .06, 0), (.14, .095, .045), b['no'], VAI, .04, quay(0, 0, .35 * s))), ('no', khoi(HOP, (.085 * s, -.11, -.02), (.045, .13, .022), b['no'], VAI, .02, quay(0, 0, .30 * s))),
              ('dau', khoi(TRU, (.365 * s, .29, 0), (.125, .050, .125), b['tai'], NHUA, 0, quay(0, 0, np.pi / 2))), ('dau', khoi(TRU, (.415 * s, .29, 0), (.080, .020, .080), b['no'], NHUA, 0, quay(0, 0, np.pi / 2)))]
    L += [('no', khoi(CAU, (0, .05, .02), (.055, .055, .050), b['vien'], VAI)), ('dau', khoi(XUYEN, (0, .325, .0), (.425, .115, .415), b['tai'], NHUA, 0, quay(np.pi / 2)))]
    p = b.get('phu')
    if b.get('mien'):
        L.append(('dau', khoi(XUYEN, (0, .70, .10), (.17, .07, .15), '#e9edf5', KIMLOAI, 0, quay(.12))))
        for i, h in enumerate((.07, .10, .14, .10, .07)):
            a = (i - 2) * .5
            L.append(('dau', khoi(PHALE, (.16 * np.sin(a), .72 + h * .6, .10 + .14 * np.cos(a)), (.028, h, .028), '#8fc8ff' if i == 2 else '#eef3fb', DAANH if i == 2 else KIMLOAI)))
    if p == 'cherry':
        L += [('than', khoi(CAU, (x, .25, .138), (.032, .032, .018), '#e0314a')) for x in (.06, .125)] + [('than', khoi(HOP, (.095, .31, .138), (.035, .008, .006), '#3b8f3a', r=.005))]
    elif p == 'nut':
        L += [('than', khoi(CAU, (0, y, .135), (.018, .018, .014), '#fff6e0', KIMLOAI)) for y in (.10, .20, .30)] + [('than', khoi(HOP, (0, .235, .128), (.028, .215, .012), b['vien'], VAI, .01)), ('than', khoi(HOP, (0, .445, .03), (.15, .03, .13), '#fbf6ee', VAI, .025))]
    elif p == 'khan':
        L += [('than', khoi(HOP, (.03 * s, .30, .145), (.045, .12, .018), b['vien'], VAI, .016, quay(0, 0, .22 * s))) for s in (1, -1)] + [('than', khoi(CAU, (0, .42, .14), (.045, .035, .03), '#e2b84a', KIMLOAI))]
    elif p == 'hoa':
        rng = np.random.default_rng(int(bo))
        for i in range(7):
            x, y = -.12 + .24 * i / 6, .08 + .30 * i / 6 + rng.uniform(-.03, .03)
            L.append(('than', khoi(CAU, (x, y, .136), (.030, .030, .012), b['vien'] if i % 2 else b['no'], VAI)))
        L.append(('than', khoi(HOP, (0, .455, 0), (.105, .035, .095), b['vien'], VAI, .03)))
    elif p == 'no':
        L += [('than', khoi(HOP, (.055 * s, .36, .145), (.055, .035, .02), b['no'], VAI, .018, quay(0, 0, .3 * s))) for s in (1, -1)] + [('than', khoi(CAU, (0, .36, .155), (.022, .022, .02), '#e2b84a', KIMLOAI))]
    elif p == 'ngoc':
        L += [('than', khoi(HOP, (0, .435, .01), (.235, .045, .150), b['vien'], VAI, .04)), ('than', khoi(PHALE, (0, .38, .15), (.035, .045, .022), '#2b66e8', DAANH))] + [('than', khoi(CAU, (.20 * np.sin(a), .385, .145 * np.cos(a) + .01), (.014,) * 3, '#ffffff', KIMLOAI)) for a in np.linspace(-1.2, 1.2, 9)]
    return L


def ban(ten):
    """Bạn chơi: Bi (tóc dựng, áo vàng), Tèo (tóc xoăn, áo đỏ), Mít (tóc nấm, váy đỏ cam)."""
    c = {'bi': ('#efae7c', '#ffc93c', '#2f9e5f', '#e9453f', '#17131a'), 'teo': ('#d99a6a', '#ff5d73', '#46829a', '#2f3440', '#5a341f'), 'mit': ('#f3b98a', '#ff8a3c', '#ff8a3c', '#ffffff', '#3a2114')}[ten]
    L = _co_ban(c[0], c[1], c[1], c[2], c[3], c[4])
    T = lambda *a, **k: khoi(*a, m=c[4], vl=TOC, **k)
    if ten == 'bi':
        L += [('dau', T(HOP, (0, .50, -.04), (.350, .155, .300), r=.10))] + [('dau', T(NON, (.24 * np.sin(a), .70 + .05 * np.cos(a * 2), .20 * np.cos(a) - .02), (.095, .14, .095), R=quay(.55 * np.cos(a), 0, -.55 * np.sin(a)))) for a in np.arange(0, 6.2, .9)]
        L += [('than', khoi(HOP, (0, .22, .135), (.13, .035, .01), '#ffffff', VAI, .01))]
    elif ten == 'teo':
        r = np.random.default_rng(4)
        L += [('dau', T(CAU, (.30 * np.sin(a) * np.cos(e), .44 + .26 * np.sin(e), .27 * np.cos(a) * np.cos(e) - .04), (.13, .12, .13))) for e, n in ((.15, 9), (.8, 6), (1.45, 1)) for a in (np.arange(n) * 2 * np.pi / n + r.uniform(0, .5)) if not (e < .3 and np.cos(a) > .55)]
        L += [('than', khoi(HOP, (.0, .23, .135), (.035, .12, .01), '#fff3dc', VAI, .01, quay(0, 0, .5)))]
    else:
        L += [('dau', T(HOP, (0, .40, -.05), (.375, .275, .300), r=.17)), ('dau', T(HOP, (0, .585, .20), (.335, .075, .125), r=.06)), ('vay', khoi(VAY, (0, -.08, 0), (.34, .14, .32), c[2], VAI, ex=(.9, 0))), ('dau', khoi(CAU, (.25, .66, .12), (.07, .05, .06), '#ffe14a'))]
    return L


def dang_dung(t, k=0.):
    z = np.zeros_like(t)
    s = np.sin(t * 2.1 + k)
    return dict(vaiT=(z, z, .14 + .03 * s), vaiP=(z, z, -.14 - .03 * s), khuyuT=(z - .25, z, z), khuyuP=(z - .25, z, z), than=(z + .01 * s, .05 * np.sin(t * .9 + k), z), y=.006 * s)


def dang_chay(ph, so=0.):
    s, c = np.sin(ph), np.cos(ph)
    z = np.zeros_like(ph)
    d = dict(chanT=(-.95 * s, z, z), chanP=(.95 * s, z, z), goiT=(.25 + .95 * np.clip(c, 0, 1) + .2, z, z), goiP=(.25 + .95 * np.clip(-c, 0, 1) + .2, z, z), than=(z + .20, .16 * s, .04 * s), hong=(z, -.10 * s, z), y=.075 * np.abs(c) - .02)
    if so:                                              # chạy vì sợ: hai tay giơ lên vẫy
        return {**d, 'vaiT': (-.3 + .2 * s, z, 2.5 + .35 * np.sin(ph * 2)), 'vaiP': (-.3 - .2 * s, z, -2.5 + .35 * np.sin(ph * 2 + 1)), 'khuyuT': (z, z, .3 * c), 'khuyuP': (z, z, -.3 * c), 'than': (z - .05, .16 * s, .07 * s)}
    return {**d, 'vaiT': (1.0 * s, z, z + .16), 'vaiP': (-1.0 * s, z, z - .16), 'khuyuT': (z - 1.35, z, z), 'khuyuP': (z - 1.35, z, z)}


def dang_nhay(u):
    s = np.sin(np.pi * np.clip(u, 0, 1))
    z = np.zeros_like(u)
    return dict(vaiT=(-.4 * s, z, .3 + 2.1 * s), vaiP=(-.4 * s, z, -.3 - 2.1 * s), khuyuT=(z - .3, z, z), khuyuP=(z - .3, z, z), chanT=(-1.05 * s, z, z + .08), chanP=(.55 * s, z, z - .08), goiT=(1.25 * s, z, z), goiP=(.9 * s, z, z), than=(.16 * np.cos(np.pi * u), z, z), y=0 * u)


def dang_khac(ten, t, k=0.):
    z = np.zeros_like(t)
    S = np.sin
    if ten == 'mung':
        a = np.abs(S(t * 8 + k))
        return dict(vaiT=(z - .2, z, 2.75 - .35 * a), vaiP=(z - .2, z, -2.75 + .35 * a), khuyuT=(z, z, -.3 * a), khuyuP=(z, z, .3 * a), chanT=(-.35 * a, z, z + .1), chanP=(-.35 * a, z, z - .1), goiT=(.7 * a, z, z), goiP=(.7 * a, z, z), y=.26 * a)
    if ten == 'vay':
        return dict(vaiT=(z - .15, z, 2.55 + .35 * S(t * 9)), vaiP=(z, z, z - .2), khuyuT=(z, z, .35 * S(t * 9 + .6)), khuyuP=(z - .7, z, z + .5), than=(z, z, .05 * S(t * 4.5)), y=.02 * np.abs(S(t * 4.5)))
    if ten == 'buon':
        return dict(vaiT=(z - .1, z, z + .08), vaiP=(z - .1, z, z - .08), than=(z + .13, z, z), dau=(z + .04, .08 * S(t * 2), z), y=z - .01)
    if ten == 'roi':
        return dict(vaiT=(.4 * S(t * 17), z, 2.3 + .5 * S(t * 23)), vaiP=(.4 * S(t * 19 + 1), z, -2.3 + .5 * S(t * 21)), chanT=(-.5 + .7 * S(t * 20), z, z + .25), chanP=(-.3 - .7 * S(t * 20), z, z - .25), goiT=(z + .6, z, z), goiP=(z + .6, z, z), than=(z - .1, z, .15 * S(t * 11)), y=z)
    if ten == 'thang_bang':
        return dict(vaiT=(z, z, 1.5 + .30 * S(t * 5.3)), vaiP=(z, z, -1.5 + .30 * S(t * 5.3)), than=(z + .05, z, .16 * S(t * 5.3 + .7)), chanT=(-.35 * S(t * 6), z, z), chanP=(.35 * S(t * 6), z, z), goiT=(.3 + .3 * S(t * 6), z, z), goiP=(.3 - .3 * S(t * 6), z, z), y=z)
    if ten == 'dung_im':
        return dict(vaiT=(z - .9, z, z + .5), vaiP=(z + .7, z, z - .5), khuyuT=(z - 1.2, z, z), khuyuP=(z - .9, z, z), chanT=(z - .7, z, z), goiT=(z + 1.1, z, z), than=(z + .12, z, .015 * S(t * 31)), y=z)
    if ten == 'truot':
        return dict(vaiT=(z - .3, z, 2.2 + .25 * S(t * 12)), vaiP=(z - .3, z, -2.2 + .25 * S(t * 12 + 1)), chanT=(z - 1.45, z, z + .15), chanP=(z - 1.45, z, z - .15), goiT=(z + .15, z, z), goiP=(z + .15, z, z), than=(z - .35, z, .08 * S(t * 7)), y=z - .36)
    if ten == 'bay':
        return dict(vaiT=(z - .2, z, 1.45 + .5 * S(t * 9)), vaiP=(z - .2, z, -1.45 - .5 * S(t * 9)), than=(z + .75, z, .1 * S(t * 2)), dau=(z - .6, z, z), chanT=(.3 + .2 * S(t * 7), z, z + .1), chanP=(.3 - .2 * S(t * 7), z, z - .1), y=.05 * S(t * 4))
    if ten == 'cuoi_om':
        return dict(vaiT=(z - .8, z, z - .25), vaiP=(z - .8, z, z + .25), khuyuT=(z - 1.3, z, z - .7), khuyuP=(z - 1.3, z, z + .7), than=(.25 + .08 * S(t * 14), z, z), y=.015 * S(t * 14))
    if ten == 'chi':
        return dict(vaiT=(z - 1.55, z, z + .15 + .06 * S(t * 10)), vaiP=(z, z, z - .9), khuyuP=(z - .2, z, z + 1.6), than=(z + .05, z, z), y=.01 * S(t * 10))
    return dang_dung(t, k)


def dung_xuong(bo_phan, pos, huong, dang, tro=None, co=1.0, nga=None):
    """bo_phan: [(khớp, khối)]; pos (N,3) là bàn chân; huong (N,) góc quanh trục đứng; dang {khớp: (rx,ry,rz)}.

    Tóc, nơ, váy chạy theo đầu và hông bằng lò xo có cản. Trả (N, số khối, 23) và vị trí đầu (N,3).
    """
    n = len(pos)
    z = np.zeros(n)
    lay = lambda k: tuple(np.broadcast_to(np.asarray(v, float), (n,)) for v in dang.get(k, (0, 0, 0)))
    tro = tro or {}
    R, P = {}, {}
    goc = quay(z if nga is None else nga, huong, z)
    vt = np.gradient(pos, axis=0) * 30
    cuc = np.einsum('nji,nj->ni', goc, vt)              # vận tốc theo hướng nhân vật
    dy = np.broadcast_to(np.asarray(dang.get('y', 0), float), (n,))
    for k, (cha, o) in KHOP.items():
        rx, ry, rz = lay(k)
        if k == 'dau':
            rx, ry, rz = rx + tro.get('cui', 0), ry + tro.get('xoay', 0), rz + tro.get('ngha', 0)
        elif k == 'than':
            rx, rz = rx + tro.get('than', 0), rz + tro.get('nghieng_than', 0)
        elif k in ('duoi', 'no', 'tocT', 'tocP', 'vay'):
            gx = np.clip(-.10 * cuc[:, 2] + .11 * cuc[:, 1], -1.5, 1.4)
            gz = np.clip(.10 * cuc[:, 0], -.8, .8)
            m = {'duoi': (1, 1.6, .28), 'no': (.16, 3.0, .35), 'tocT': (.30, 2.4, .35), 'tocP': (.30, 2.4, .35), 'vay': (.10, 2.6, .40)}[k]
            bu = lay('dau')[0] + tro.get('cui', 0) if k != 'vay' else 0
            q = lo_xo(np.stack([-gx * m[0] * -1 * -1 - bu * m[0], gz * m[0]], 1), m[1], m[2])
            rx, rz = rx + np.clip(q[:, 0] * -1, -.35, 1.7) * (1 if k != 'vay' else .6), rz + q[:, 1]
        r = quay(rx, ry, rz)
        if cha is None:
            o = np.array(o) + np.stack([z, dy, z], 1)
            P[k] = pos + np.einsum('nij,nj->ni', goc, o) * co
            R[k] = goc @ r
        else:
            o = np.tile(np.array(o, float), (n, 1))
            if k in ('vaiT', 'vaiP'):
                o[:, 1] += .055 * tro.get('nhun', 0) + .006 * tro.get('tho', 0)
            P[k] = P[cha] + np.einsum('nij,nj->ni', R[cha], o) * co
            R[k] = R[cha] @ r
    nh = {}
    for i, (k, v) in enumerate(bo_phan):
        nh.setdefault(k, []).append(v)
    ra = [dat_nhom(np.stack(v), P[k], R[k], co) for k, v in nh.items()]
    return np.concatenate(ra, 1), P['dau'] + np.einsum('nij,j->ni', R['dau'], np.array([0, .31, 0.])) * co


def gan_mat(ks, i):
    """Chỉ số khuôn mặt cho khối đầu."""
    m = ks[..., 19] == MATVL
    ks[..., 20] = np.where(m, i, ks[..., 20])
    return ks
