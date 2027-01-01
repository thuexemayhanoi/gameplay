"""12 chủ đề bối cảnh: trời, chất lỏng, bảng màu sàn, đồ trang trí, kiểu quái, kiểu vật rơi, không khí nhạc."""
import numpy as np
from .khoi import *


def _n(*k):
    return np.stack(k)


def dao(r, m='#8a5a3c', c='#67c05a', h=1.6):
    return _n(khoi(TRU, (0, -.15, 0), (r, .16, r), c, DAT), khoi(NON, (0, -.3 - h / 2, 0), (r * .93, h / 2, r * .93), m, DAT, R=quay(np.pi)))


def cay(r):
    h = r.uniform(.7, 1.2)
    return np.concatenate([dao(r.uniform(1.1, 1.7)), _n(khoi(TRU, (0, h * .5, 0), (.14, h * .6, .14), '#8a5a3c'), khoi(HOP, (0, h + .45, 0), (.62, .5, .62), '#4fb257', NHUA, .22), khoi(HOP, (.2, h + 1.0, .1), (.38, .34, .38), '#6fce6a', NHUA, .18))])


def thong(r):
    return np.concatenate([dao(r.uniform(1.2, 1.7), '#9fb7d8', '#f4f9ff')] + [_n(khoi(NON, (0, .55 + .55 * i, 0), (.85 - .2 * i, .48, .85 - .2 * i), '#3f8f7a' if i % 2 else '#4aa58a', DAT), khoi(NON, (0, .80 + .55 * i, 0), (.50 - .14 * i, .26, .50 - .14 * i), '#ffffff')) for i in range(3)])


def nui(m, m2):
    def f(r):
        h = r.uniform(2, 4.5)
        return _n(khoi(NON, (0, h - 2.4, 0), (h * .62, h, h * .62), m, DAT, R=quay(0, r.uniform(0, 3))), khoi(NON, (h * .5, h * .55 - 2.4, .4), (h * .4, h * .6, h * .4), m2, DAT))
    return f


def pha_le(*ms):
    def f(r):
        return np.concatenate([dao(1.2, '#7d8fc4', ms[0])] + [khoi(PHALE, (r.uniform(-.6, .6), r.uniform(.3, .9), r.uniform(-.6, .6)), (.26, r.uniform(.6, 1.5), .26), ms[r.integers(len(ms))], DAANH, R=quay(r.uniform(-.3, .3), 0, r.uniform(-.3, .3)))[None] for _ in range(5)])
    return f


def keo_mut(r):
    m = ['#ff6fa5', '#7ed0ff', '#ffd34a', '#a98bff'][r.integers(4)]
    return np.concatenate([dao(1.1, '#f7b0cf', '#fff2f8'), _n(khoi(TRU, (0, .9, 0), (.07, 1.1, .07), '#ffffff'), khoi(TRU, (0, 2.5, 0), (.85, .16, .85), m, NHUA, R=quay(np.pi / 2)), khoi(XUYEN, (0, 2.5, .1), (.62, .35, .62), '#ffffff', NHUA, R=quay(np.pi / 2)), khoi(XUYEN, (0, 2.5, .13), (.30, .25, .30), '#ffffff', NHUA, R=quay(np.pi / 2)))])


def keo_gay(r):
    k = [khoi(TRU, (0, .9, 0), (.17, 1.3, .17), '#ff4d6d', SOC, ex=(3, 1))]
    for a in np.linspace(0, np.pi, 8):
        k.append(khoi(CAU, (.5 - .5 * np.cos(a), 2.2 + .5 * np.sin(a), 0), (.19,) * 3, '#ff4d6d' if int(a * 2.6) % 2 else '#ffffff'))
    return np.concatenate([dao(1.0, '#f7b0cf', '#ffffff'), np.stack(k)])


def coc(r, co=1.0):
    m = ['#d9a574', '#c98b5a', '#e7b7c8', '#b7d6a0'][r.integers(4)]
    k = [khoi(TRU, (0, .9, 0), (.62, .85, .62), m, NHUA), khoi(TRU, (0, 1.78, 0), (.70, .07, .70), '#ffffff'), khoi(CAU, (0, 1.82, 0), (.60, .42, .60), '#fdf1e2', DAANH), khoi(TRU, (.15, 2.3, 0), (.07, .85, .07), '#ff5d8a', SOC, R=quay(0, 0, -.16), ex=(3, 1))]
    k += [khoi(CAU, (.56 * np.cos(a), .25 + .17 * (i % 3), .56 * np.sin(a)), (.12,) * 3, '#3a2018') for i, a in enumerate(np.arange(0, 6.2, .52))]
    return dat_nhom(np.stack(k), (0, 0, 0), None, co)


def binh(r):
    k = [khoi(CAU, (0, .95, 0), (.72, .85, .72), '#f6f8fd', NHUA), khoi(TRU, (0, 1.85, 0), (.26, .3, .26), '#f6f8fd'), khoi(XUYEN, (0, 2.12, 0), (.34, .30, .34), '#2f57b8'), khoi(XUYEN, (0, 1.35, 0), (.68, .22, .68), '#2f57b8'), khoi(XUYEN, (0, .55, 0), (.70, .22, .70), '#2f57b8'), khoi(TRU, (0, .05, 0), (.42, .12, .42), '#2f57b8')]
    k += [khoi(CAU, (.70 * np.cos(a), .95, .70 * np.sin(a)), (.10, .16, .10), '#4f7be0') for a in np.arange(0, 6.2, .78)]
    return np.concatenate([dao(1.1, '#9a7a5a', '#e9dcc0'), np.stack(k)])


def tre(r):
    k = []
    for i in range(6):
        x, z, h = r.uniform(-.8, .8), r.uniform(-.8, .8), r.uniform(1.6, 3)
        for j in range(4):
            k.append(khoi(TRU, (x, h * (j + .5) / 2, z), (.10, h / 4 * .96, .10), '#6fb356' if j % 2 else '#86c566'))
        k += [khoi(HOP, (x + .28 * np.cos(a), h * 1.9 + .1 * np.sin(a * 3), z + .28 * np.sin(a)), (.30, .02, .07), '#58a84a', NHUA, .01, quay(0, -a, .35)) for a in (r.uniform(0, 2), r.uniform(2, 4), r.uniform(4, 6))]
    return np.concatenate([dao(1.4, '#8a6a4a', '#9bd07a'), np.stack(k)])


def den_long(r):
    m = ['#ff5a3c', '#ffb52e', '#ff7fb0'][r.integers(3)]
    return _n(khoi(TRU, (0, 0, 0), (.08, 2.6, .08), '#6a4630'), khoi(HOP, (.5, 2.5, 0), (.55, .05, .05), '#6a4630', r=.02), khoi(CAU, (.95, 1.85, 0), (.42, .48, .42), m, SANG, ex=(.55, 0)), khoi(TRU, (.95, 2.33, 0), (.2, .06, .2), '#4a2f20'), khoi(TRU, (.95, 1.36, 0), (.2, .06, .2), '#4a2f20'), khoi(HOP, (.95, 1.1, 0), (.03, .22, .03), '#ffd34a', r=.01))


def sap_hang(r):
    m = ['#ff6b5e', '#46b5a5', '#ffc93c'][r.integers(3)]
    k = [khoi(HOP, (0, .45, 0), (1.1, .45, .6), '#b98354', NHUA, .05), khoi(HOP, (-1, 1.3, .45), (.05, 1, .05), '#7a5236', r=.02), khoi(HOP, (1, 1.3, .45), (.05, 1, .05), '#7a5236', r=.02), khoi(HOP, (0, 2.25, .1), (1.3, .08, .85), m, SOC, .03, quay(.25), (5, 0))]
    k += [khoi(CAU, (x, 1.02, .1), (.17,) * 3, q) for x, q in zip((-.75, -.35, .05, .45, .8), ('#ff7a3c', '#ffd34a', '#7bcf5a', '#ff5d73', '#ffa84a'))]
    return np.concatenate([dao(1.7, '#6a5060', '#a5867a'), np.stack(k)])


def hanh_tinh(r):
    (m, v), h = [('#ff9a5a', '#ffd9a0'), ('#7fb0ff', '#dfe9ff'), ('#c78bff', '#f0d6ff'), ('#6fd6b0', '#d6ffe9')][r.integers(4)], r.uniform(-1, 5)
    s = r.uniform(.7, 1.8)
    return _n(khoi(CAU, (0, h, 0), (s,) * 3, m), khoi(XUYEN, (0, h, 0), (s * 1.75, s * .22, s * 1.75), v, NHUA, R=quay(.5, 0, .3)))


def sach(r):
    k, y = [], 0
    for i in range(r.integers(3, 6)):
        m = ['#e9575c', '#3f8fe0', '#ffc23c', '#5cb85c', '#9a6be0'][r.integers(5)]
        k += [khoi(HOP, (0, y + .17, 0), (.95, .17, .65), m, NHUA, .04, quay(0, r.uniform(-.3, .3))), khoi(HOP, (.05, y + .17, .02), (.93, .12, .655), '#fbf6ea', r=.01, R=quay(0, 0))]
        y += .35
    return np.concatenate([dao(1.4, '#9a7a5a', '#8fd27a'), np.stack(k)])


def but_chi(r):
    return np.concatenate([dao(.9, '#9a7a5a', '#8fd27a'), _n(khoi(TRU, (0, 1.3, 0), (.24, 1.3, .24), '#ffc93c'), khoi(NON, (0, 2.9, 0), (.24, .32, .24), '#f2d2a8'), khoi(NON, (0, 3.12, 0), (.09, .12, .09), '#3a3a44'), khoi(TRU, (0, .05, 0), (.25, .14, .25), '#ff7f9a'))])


def du(r):
    m = ['#ff6b5e', '#3fb0e0', '#ffc23c'][r.integers(3)]
    return np.concatenate([dao(1.6, '#e0b878', '#ffe2a6'), _n(khoi(TRU, (0, 1, 0), (.06, 1.2, .06), '#ffffff'), khoi(NON, (0, 2.25, 0), (1.35, .38, 1.35), m), khoi(CAU, (.9, .15, .7), (.28,) * 3, '#ffffff'), khoi(HOP, (-.5, .06, .7), (.3, .05, .7), '#7fd6e8', NHUA, .03))])


def dua(r):
    k = [khoi(TRU, (.10 * i, .35 + .5 * i, 0), (.15, .30, .15), '#a87848', DAT, R=quay(0, 0, -.18)) for i in range(5)]
    k += [khoi(HOP, (.5 + .62 * np.cos(a), 2.72, .62 * np.sin(a)), (.68, .04, .18), '#4fb560', NHUA, .03, quay(0, -a, -.38)) for a in np.arange(0, 6.2, .9)] + [khoi(CAU, (.5 + .16 * np.cos(a), 2.5, .16 * np.sin(a)), (.13,) * 3, '#7a4a2a') for a in (0, 2, 4)]
    return np.concatenate([dao(1.6, '#e0b878', '#ffe2a6'), np.stack(k)])


def bi_ngo(r):
    k = [khoi(CAU, (.34 * np.cos(a), .48, .34 * np.sin(a)), (.36, .46, .36), '#ff8a2e') for a in np.arange(0, 6.2, 1.05)] + [khoi(TRU, (0, .98, 0), (.08, .18, .08), '#4a7a3a', R=quay(.2))]
    k += [khoi(PHALE, (x, .6, -.69 * s), (.11, .11, .04), '#ffe14a', SANG, ex=(1.2, 0)) for x in (-.24, .24) for s in (1, -1)] + [khoi(HOP, (0, .34, -.70 * s), (.26, .05, .03), '#ffe14a', SANG, .02, ex=(1.2, 0)) for s in (1, -1)]
    return np.concatenate([dao(1.2, '#4a3a5a', '#6a5a8a'), np.stack(k)])


def cay_kho(r):
    k = [khoi(TRU, (0, .9, 0), (.16, 1.1, .16), '#3a2f48', DAT)] + [khoi(HOP, (.45 * s, 1.5 + .35 * i, 0), (.5, .06, .06), '#3a2f48', DAT, .03, quay(0, .8 * i, .6 * s)) for i, s in enumerate((1, -1, 1))]
    return np.concatenate([dao(1.1, '#4a3a5a', '#6a5a8a'), np.stack(k)])


def may(r):
    return np.stack([khoi(CAU, (x * 1.1, r.uniform(-.2, .3), r.uniform(-.5, .5)), (r.uniform(.8, 1.3), r.uniform(.55, .8), r.uniform(.7, 1)), '#ffffff', VAI) for x in (-1.3, -.4, .5, 1.4)])


def banh(r):
    m = ['#ff8fb8', '#8a5230', '#a6e0c8'][r.integers(3)]
    k = [khoi(XUYEN, (0, 1.2, 0), (1.05, 1.5, 1.05), '#e0a566', DAT, R=quay(np.pi / 2)), khoi(XUYEN, (0, 1.2, .10), (1.03, 1.42, 1.03), m, NHUA, R=quay(np.pi / 2))]
    k += [khoi(HOP, (.86 * np.cos(a), 1.2 + .86 * np.sin(a), .36), (.075, .022, .022), ['#ffe14a', '#ffffff', '#5ac8ff'][i % 3], NHUA, .02, quay(0, 0, a * 3)) for i, a in enumerate(np.arange(0, 6.2, .42))]
    return np.concatenate([dao(1.2, '#f7b0cf', '#fff2f8'), np.stack(k)])


def _mt(tren, giua, duoi, nang='#fff2dc', hnang=(-.45, .9, -.35), mn=1.15, mtr='#a9a9bb', long=('#7a1408', '#ff5a10', '#ffe070'), kieu=0, phat=1.0, suong=(34, 105), may=.8, sao=0, cv=0, qs=.5):
    m = np.zeros(64, np.float32)
    for i, h in ((0, tren), (3, giua), (6, duoi), (9, giua), (18, mtr), (21, long[0]), (24, long[1]), (27, long[2])):
        m[i:i + 3] = mau(h)
    m[12:15] = mau(nang) * mn
    m[15:18] = np.array(hnang) / np.linalg.norm(hnang)
    m[30:38] = (*suong, phat, may, sao, cv, kieu, qs)
    return m


CHU_DE = {
    'dung_nham': dict(ten='Tháp dung nham', mt=_mt('#6f8fe0', '#f2b8dc', '#ffb48a', cv=1), san=['#8f6be8', '#3fc98a', '#ffc93c', '#ff7fa8', '#58b8ff', '#ff9a4a'], do=[nui('#a86a5a', '#8f5648'), cay, nui('#b87a62', '#96604e')], quai='#c8432b', roi='da', hat=('#ffb040', .05, .9, 0), nhac=0),
    'bang': dict(ten='Lâu đài băng', mt=_mt('#4f86dc', '#cfe8ff', '#e4f3ff', long=('#2f7fc0', '#62b6e8', '#f0fbff'), kieu=1, phat=.2, mtr='#a9b6d2', may=.9), san=['#8fd0f5', '#e9f5ff', '#b6a8f5', '#7fe0d6', '#ffb3d1', '#a8d8ff'], do=[pha_le('#9fe0ff', '#c9b8ff', '#e9f8ff'), thong, nui('#c4dcf5', '#a8c8ec')], quai='#e9f4ff', roi='tuyet', hat=('#ffffff', .05, -.9, 4), nhac=1),
    'keo': dict(ten='Xứ sở bánh kẹo', mt=_mt('#8fb6ff', '#ffd3e8', '#ffe6d0', long=('#f58ab8', '#ffb7d4', '#fff4fa'), kieu=1, phat=.2, mtr='#bdb0bd', cv=.8), san=['#ff9cc4', '#fff0a8', '#a6e8c8', '#9fd0ff', '#ffc49a', '#cdb2ff'], do=[keo_mut, keo_gay, banh], quai='#ff8ac0', roi='keo', hat=('#fff0fa', .05, .5, 2), nhac=2),
    'tra_sua': dict(ten='Phố trà sữa', mt=_mt('#86b8ea', '#ffe9cf', '#ffe2bd', long=('#a8693c', '#d19a68', '#f8e3c6'), kieu=1, phat=.2, mtr='#b8ada8'), san=['#e0a878', '#fff0dc', '#ff9fb0', '#b5d99c', '#ffcf70', '#c9a0e0'], do=[coc, cay, coc], quai='#4a2a1c', roi='tran_chau', hat=('#fff2dc', .04, .5, 4), nhac=2),
    'su': dict(ten='Bảo tàng gốm sứ', mt=_mt('#3f6fc4', '#dfe9fb', '#f4ead6', long=('#2c56b0', '#5f8fe0', '#e9f2ff'), kieu=1, phat=.2, mtr='#b2b4c4'), san=['#f4f6fb', '#5f86d8', '#e6d3a8', '#a8c0ee', '#f0b8a0', '#dfe6f6'], do=[binh, tre, binh], quai='#3f66c8', roi='binh', hat=('#dfe9ff', .04, .4, 4), nhac=3),
    'rung_tre': dict(ten='Rừng tre', mt=_mt('#6fb8d8', '#e6f6d8', '#d2efc0', long=('#2f8f7a', '#5cc0a0', '#e0fff0'), kieu=1, phat=.2, mtr='#a8b4a8'), san=['#9bd07a', '#e9d8a0', '#7cc4a0', '#d8a878', '#b8e08a', '#f0c890'], do=[tre, cay, tre], quai='#4f8f4a', roi='mang', hat=('#eaffb0', .05, .4, 0), nhac=3),
    'tren_may': dict(ten='Thành phố trên mây', mt=_mt('#3f86ea', '#bfe2ff', '#eaf6ff', long=('#a8cdf0', '#dcecfb', '#ffffff'), kieu=2, phat=.1, mtr='#b0b8ca', cv=1), san=['#ffffff', '#8fc8ff', '#ffd76a', '#ffb0c8', '#b8f0d0', '#cabfff'], do=[may, may, cay], quai='#8f9ab8', roi='sao', hat=('#ffffff', .05, .3, 4), nhac=2),
    'vu_tru': dict(ten='Trạm vũ trụ', mt=_mt('#0c0a2c', '#3a2468', '#7a3a8a', mn=1.05, mtr='#8a86b8', long=('#1a0f48', '#5a2fa0', '#ff9af0'), kieu=0, phat=.55, may=0, sao=1, suong=(45, 140), qs=.7), san=['#6a5ae0', '#3fc0e0', '#ff6fb0', '#e0e4f8', '#8f7aff', '#ffc24a'], do=[hanh_tinh, hanh_tinh, pha_le('#8fe0ff', '#ff9ae8')], quai='#58e08a', roi='sao', hat=('#bfe0ff', .04, .3, 2), nhac=4),
    'bien': dict(ten='Đảo biển', mt=_mt('#2f8fe8', '#c4ecff', '#dff6ff', long=('#1590b8', '#3cc4d8', '#ffffff'), kieu=1, phat=.2, mtr='#b0b8bc'), san=['#ffdf9a', '#5cd0d8', '#ff8f7a', '#fff6e0', '#ffc04a', '#8fe0b8'], do=[dua, du, dua], quai='#ff6f52', roi='dua', hat=('#ffffff', .04, .4, 4), nhac=2),
    'cho_dem': dict(ten='Chợ đêm', mt=_mt('#14163f', '#4a3474', '#a0567a', nang='#ffd9b0', mn=1.0, mtr='#9488b0', long=('#2a1f58', '#5a3f90', '#ffb06a'), kieu=1, phat=.3, may=.2, sao=.8, qs=.75), san=['#d8605a', '#f0b04a', '#5a78c8', '#58b090', '#e88ab0', '#c8a070'], do=[den_long, sap_hang, den_long], quai='#d84a3a', roi='den', hat=('#ffcf70', .06, .6, 0), nhac=0),
    'truong': dict(ten='Trường học khổng lồ', mt=_mt('#5aa8f0', '#e4f4ff', '#f4f6e0', long=('#3a7a5a', '#5cae80', '#eafff0'), kieu=1, phat=.2, mtr='#b4b6ba'), san=['#ffd34a', '#6fb7ff', '#ff8a7a', '#8fd88a', '#f6f2e4', '#c0a0f0'], do=[sach, but_chi, cay], quai='#5a6ad0', roi='sach', hat=('#ffffff', .04, .4, 4), nhac=2),
    'nha_ma': dict(ten='Lâu đài ma vui vẻ', mt=_mt('#1c1440', '#5a3a80', '#8a5a90', nang='#d6ccff', mn=.95, mtr='#9086b4', long=('#2c5a2a', '#62c04a', '#d8ff8a'), kieu=0, phat=.55, may=.3, sao=.6, suong=(28, 90), qs=.7), san=['#8a6ad0', '#58a878', '#e08a4a', '#6a78b8', '#c070b0', '#a0a8c0'], do=[bi_ngo, cay_kho, bi_ngo], quai='#e8e6ff', roi='bi_ngo', hat=('#b8ff8a', .06, .5, 0), nhac=5),
}


def vat_roi(k):
    """Vật rơi từ trời, tâm ở gốc, bán kính khoảng 0,5."""
    if k == 'tuyet':
        return _n(khoi(CAU, (0, 0, 0), (.55,) * 3, '#f7fbff'))
    if k == 'keo':
        return _n(khoi(CAU, (0, 0, 0), (.42, .42, .42), '#ff6fa5'), khoi(NON, (.55, 0, 0), (.24, .2, .24), '#ffd0e4', R=quay(0, 0, np.pi / 2)), khoi(NON, (-.55, 0, 0), (.24, .2, .24), '#ffd0e4', R=quay(0, 0, -np.pi / 2)))
    if k == 'tran_chau':
        return _n(khoi(CAU, (0, 0, 0), (.52,) * 3, '#3a2018'), khoi(CAU, (-.2, .3, .25), (.12, .09, .09), '#a07a68'))
    if k == 'binh':
        return dat_nhom(binh(np.random.default_rng(1))[2:], (0, -.55, 0), None, .55)
    if k == 'mang':
        return _n(*[khoi(NON, (0, -.3 + .3 * i, 0), (.34 - .08 * i, .30, .34 - .08 * i), '#c49a5a' if i % 2 else '#a87c44', DAT) for i in range(3)])
    if k == 'sao':
        return _n(*[khoi(PHALE, (.24 * np.cos(a), .24 * np.sin(a), 0), (.17, .36, .14), '#ffd34a', KIMLOAI, R=quay(0, 0, a - np.pi / 2)) for a in np.pi / 2 + np.arange(5) * 2 * np.pi / 5])
    if k == 'dua':
        return _n(khoi(CAU, (0, 0, 0), (.45, .5, .45), '#7a4a2a', DAT), *[khoi(CAU, (x, .2, .38), (.06,) * 3, '#3a2014') for x in (-.14, .14)])
    if k == 'den':
        return _n(khoi(CAU, (0, 0, 0), (.42, .48, .42), '#ff5a3c', SANG, ex=(.6, 0)), khoi(TRU, (0, .48, 0), (.2, .07, .2), '#4a2f20'), khoi(TRU, (0, -.48, 0), (.2, .07, .2), '#4a2f20'))
    if k == 'sach':
        return _n(khoi(HOP, (0, 0, 0), (.48, .16, .62), '#e9575c', NHUA, .04), khoi(HOP, (.04, 0, 0), (.46, .11, .63), '#fbf6ea', r=.01))
    if k == 'bi_ngo':
        return dat_nhom(bi_ngo(np.random.default_rng(1))[2:], (0, -.42, 0), None, .8)
    return _n(khoi(HOP, (0, 0, 0), (.42, .40, .44), '#7a5048', DAT, .14), khoi(HOP, (.2, .2, .1), (.25, .25, .25), '#ff8a3c', SANG, .1, ex=(.5, 0)))


def quai(m, n_rang=6):
    """Quái khối ngộ nghĩnh, mặt nhìn về +z; (thân, hàm trên) để há ngậm riêng."""
    t = [khoi(HOP, (0, .75, 0), (1.05, .55, .85), m, NHUA, .25), khoi(HOP, (0, .95, .30), (.88, .30, .62), '#7a1626', NHUA, .1), khoi(HOP, (0, .98, .62), (.45, .08, .45), '#ff7f9a', NHUA, .07)]
    t += [khoi(NON, (-.72 + 1.44 * i / (n_rang - 1), 1.38, .78), (.12, .16, .10), '#ffffff') for i in range(n_rang)]
    t += [khoi(HOP, (.62 * s, .18, .1), (.28, .2, .42), m, NHUA, .12) for s in (1, -1)] + [khoi(HOP, (1.15 * s, .9, .2), (.16, .34, .2), m, NHUA, .1, quay(-.6, 0, .4 * s)) for s in (1, -1)]
    h = [khoi(HOP, (0, .55, 0), (1.10, .55, .90), m, NHUA, .28)] + [khoi(NON, (-.72 + 1.44 * i / (n_rang - 1), .0, .84), (.12, .16, .10), '#ffffff', R=quay(np.pi)) for i in range(n_rang)]
    for s in (1, -1):
        h += [khoi(CAU, (.42 * s, 1.0, .62), (.30, .32, .26), '#ffffff'), khoi(CAU, (.38 * s, .98, .84), (.14, .16, .08), '#1d1820'), khoi(HOP, (.42 * s, 1.34, .70), (.30, .07, .12), '#1d1820', NHUA, .04, quay(0, 0, -.38 * s)), khoi(NON, (.62 * s, 1.30, -.1), (.17, .34, .17), '#fff0c8', R=quay(0, 0, -.35 * s))]
    return np.stack(t), np.stack(h)
