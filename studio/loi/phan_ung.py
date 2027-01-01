"""Reaction Engine: biến dòng sự kiện của màn game thành biểu cảm, dáng người và thao tác phím cho NHÂN VẬT KHỐI.

Dòng chảy: sự kiện -> ánh xạ (độ trễ, ưu tiên, nguội) -> máy trạng thái cảm xúc -> trộn chuyển động bằng lò xo -> kênh theo khung.
Cùng hạt giống thì ra cùng kết quả. Không có gì viết tay riêng cho từng tập.
"""
import numpy as np

FPS = 30
# Kênh mặt theo thứ tự của veMat() trong dung.cpp
MAT = ['matT', 'matP', 'mayT', 'mayP', 'nghieng', 'cuoi', 'ha', 'be', 'tron', 'rang', 'luoi', 'nhinx', 'nhiny', 'matcuoi', 'hong', 'mohoi', 'nuocmat', 'conngoi', 'lech']
NGUOI = ['cui', 'xoay', 'ngha', 'than', 'nghieng_than', 'nhun', 'rung']
# tên: (mặt..., người..., thời gian vào, giữ, ra). Kênh không ghi thì về mức bình thường.
GOC = dict(matT=1, matP=1, mayT=0, mayP=0, nghieng=0, cuoi=.25, ha=0, be=0, tron=0, rang=0, luoi=0, nhinx=0, nhiny=0, matcuoi=0, hong=.5, mohoi=0, nuocmat=0, conngoi=1, lech=0,
           cui=0, xoay=0, ngha=0, than=0, nghieng_than=0, nhun=0, rung=0, vao=.18, giu=.9, ra=.45)
BIEU_CAM = {k: {**GOC, **v} for k, v in {
    'binh_thuong': dict(),
    'tap_trung': dict(matT=.72, matP=.72, mayT=-.45, mayP=-.45, nghieng=-.35, cuoi=0, tron=.15, cui=.10, than=.14, vao=.3, giu=1.6),
    'mim_cuoi': dict(cuoi=.8, be=.25, hong=.8, mayT=.2, mayP=.2, ngha=.05),
    'cuoi_lon': dict(cuoi=1, ha=.72, be=.5, rang=1, matcuoi=1, hong=1, mayT=.5, mayP=.5, cui=-.14, rung=1, nhun=.35, vao=.12, giu=1.1),
    'phan_khich': dict(cuoi=1, ha=.55, be=.45, rang=1, matT=1.15, matP=1.15, mayT=.9, mayP=.9, conngoi=1.18, hong=1, cui=-.08, than=.10, rung=.45, nhun=.3, vao=.10),
    'ngac_nhien': dict(matT=1.3, matP=1.3, mayT=1.1, mayP=1.1, cuoi=0, ha=.42, tron=.9, conngoi=.82, cui=-.10, than=-.10, nhun=.35, vao=.07, giu=.7),
    'hoang_hot': dict(matT=1.32, matP=1.32, mayT=1, mayP=1, nghieng=.5, cuoi=-.6, ha=.75, be=.35, rang=.6, conngoi=.62, mohoi=1, cui=-.08, than=-.16, nhun=.7, rung=.5, vao=.06, giu=.9),
    'so_hai': dict(matT=1.2, matP=1.2, mayT=.7, mayP=.7, nghieng=.95, cuoi=-.9, ha=.3, be=.7, rang=1, conngoi=.55, mohoi=.8, cui=.05, than=-.12, nhun=.9, rung=.35, giu=1.2),
    'ha_mieng': dict(matT=1.25, matP=1.25, mayT=.95, mayP=.95, cuoi=-.1, ha=1, tron=.45, conngoi=.8, cui=-.05, vao=.09, giu=1),
    'cau_may': dict(matT=.8, matP=.8, mayT=-.7, mayP=-.7, nghieng=-.9, cuoi=-.55, tron=.1, cui=.08, than=.08),
    'kho_hieu': dict(matT=1.1, matP=.72, mayT=.95, mayP=-.5, cuoi=-.15, lech=.9, ngha=.24, xoay=.12, vao=.22, giu=1.1),
    'that_vong': dict(matT=.55, matP=.55, mayT=.1, mayP=.1, nghieng=.8, cuoi=-.9, hong=.2, cui=.19, than=-.10, nhun=-.5, nhiny=-.5, vao=.35, giu=1.5, ra=.7),
    'tiec_nuoi': dict(matT=.75, matP=.75, mayT=.4, mayP=.4, nghieng=.9, cuoi=-.5, tron=.2, cui=.14, ngha=-.16, nhinx=.6, nhiny=-.3, vao=.28, giu=1.3, ra=.6),
    'cang_thang': dict(matT=1.05, matP=1.05, mayT=-.2, mayP=-.2, nghieng=-.5, cuoi=-.35, be=.55, rang=1, ha=.10, mohoi=.55, conngoi=.85, cui=.06, than=.20, nhun=.4, rung=.12, giu=1.4),
    'dac_y': dict(matT=.62, matP=.62, mayT=.75, mayP=.1, cuoi=.95, be=.3, lech=.7, hong=.8, cui=-.16, ngha=.12, than=-.05, giu=1.2),
    'gian_doi': dict(matT=.85, matP=.85, mayT=-.6, mayP=-.6, nghieng=-1, cuoi=-.7, ha=.32, be=.5, rang=1, hong=1, cui=.05, than=.16, rung=.4, nhun=.5, gan=1, vao=.10),
    'hoi_hop': dict(matT=1.15, matP=1.15, mayT=.5, mayP=.5, nghieng=.4, cuoi=-.1, tron=.5, conngoi=.9, mohoi=.3, than=.16, rung=.10, giu=1.4),
    'mung_thang': dict(cuoi=1, ha=.85, be=.55, rang=1, luoi=.4, matcuoi=1, hong=1, mayT=.9, mayP=.9, cui=-.20, rung=.8, nhun=.6, vao=.09, giu=1.8),
    'bat_luc': dict(matT=.45, matP=.45, mayT=.35, mayP=.35, nghieng=.5, cuoi=-.4, be=.3, hong=.2, ngha=.20, than=-.20, nhun=1, vao=.25, giu=1.4, ra=.6),
    'treu_choc': dict(matT=.25, matP=1.05, mayT=-.1, mayP=.7, cuoi=1, ha=.16, luoi=1, lech=.5, hong=1, ngha=-.18, cui=-.05, giu=1.1),
}.items()}
# sự kiện: (các biểu cảm có thể chọn, trễ nhỏ nhất, trễ lớn nhất, ưu tiên 0-9, nguội giây, cường độ gốc)
ANH_XA = {
    'bat_dau': (['phan_khich', 'mim_cuoi'], .10, .20, 3, 3, .9),
    'chay': (['tap_trung'], .05, .15, 1, 4, .7),
    'nhay': (['tap_trung', 'mim_cuoi'], .02, .08, 1, 1.5, .6),
    'dap': (['mim_cuoi', 'binh_thuong'], .10, .20, 0, 2, .5),
    'ne': (['cang_thang', 'hoang_hot'], .12, .22, 5, 1, .9),
    'suyt': (['hoang_hot', 'ha_mieng'], .14, .26, 7, .8, 1),
    'bi_duoi': (['so_hai', 'cang_thang'], .20, .32, 5, 2, .95),
    'nhat': (['mim_cuoi', 'dac_y'], .16, .28, 2, 1.2, .8),
    'ban_rot': (['cuoi_lon', 'ngac_nhien', 'treu_choc'], .25, .42, 5, 1.5, .95),
    'rot': (['hoang_hot', 'ha_mieng'], .08, .16, 9, .5, 1),
    'thua': (['that_vong', 'bat_luc', 'tiec_nuoi'], .30, .48, 8, 2, 1),
    'thang': (['mung_thang', 'phan_khich'], .12, .22, 8, 2, 1),
    'dich_gia': (['ngac_nhien', 'ha_mieng'], .22, .36, 8, 2, 1),
    'choi_lai': (['cau_may', 'tap_trung'], .20, .35, 4, 2, .8),
    'bat_ngo': (['ngac_nhien', 'kho_hieu'], .16, .30, 6, 1, 1),
    'chon': (['hoi_hop', 'kho_hieu'], .10, .20, 3, 1.5, .9),
    'bi_danh': (['gian_doi', 'hoang_hot'], .10, .20, 7, 1, 1),
    'bay_len': (['phan_khich', 'ha_mieng'], .10, .20, 5, 1, .9),
    'dung_yen': (['hoi_hop', 'cang_thang'], .08, .16, 4, 1.5, .9),
}


def chon_phan_ung(su_kien, kich_ban, seed):
    """Xếp các phản ứng theo thời gian, giải quyết tranh chấp, trả danh sách trạng thái đã chốt.

    su_kien: [{t, loai, manh?}] từ màn game. kich_ban: [(t, biểu cảm, tới)] là cảm xúc nền của từng câu thoại.
    """
    r = np.random.default_rng(seed)
    ung, nguoi, truoc, nhat_ky = [], {}, None, []
    for e in sorted(su_kien, key=lambda e: e['t']):
        if e['loai'] not in ANH_XA:
            continue
        ds, a, b, uu, ng, manh = ANH_XA[e['loai']]
        if e['t'] < nguoi.get(e['loai'], -9):
            nhat_ky.append({'t': round(e['t'], 2), 'loai': e['loai'], 'bo': 'đang nguội'})
            continue
        nguoi[e['loai']] = e['t'] + ng
        chon = [x for x in ds if x != truoc] or ds
        truoc = str(r.choice(chon))
        ung.append(dict(t=e['t'] + r.uniform(a, b), ten=truoc, uu=uu, manh=float(np.clip(manh * e.get('manh', 1) * r.uniform(.88, 1.1), .3, 1.15)), goc=e['loai'], tsk=e['t']))
    for t, ten, toi in kich_ban:                       # lời thoại là nền: ưu tiên thấp nhưng kéo dài cả câu
        ung.append(dict(t=t, ten=ten, uu=2.5, manh=float(r.uniform(.8, 1)), goc='loi', tsk=t, toi=toi))
    ung.sort(key=lambda u: u['t'])
    ra, dang = [], None
    for u in ung:
        bc = BIEU_CAM[u['ten']]
        u['den'] = max(u.get('toi', 0), u['t'] + bc['giu'] * r.uniform(.85, 1.25))
        if dang and u['t'] < dang['den'] and u['uu'] < dang['uu']:
            con = u['den'] - dang['den']               # việc quan trọng hơn đang diễn: câu thoại thì chờ, phản ứng nhỏ thì bỏ
            if u['goc'] == 'loi' and con > .5:
                u['t'] = dang['den']
            else:
                nhat_ky.append({'t': round(u['t'], 2), 'loai': u['goc'], 'bo': 'nhường ' + dang['ten']})
                continue
        if dang and dang['goc'] != 'loi' and u['t'] - dang['t'] < .35:      # hai phản xạ dính nhau: giữ cái quan trọng hơn, không giật hai lần
            if u['uu'] <= dang['uu']:
                if u['goc'] != 'loi':
                    nhat_ky.append({'t': round(u['t'], 2), 'loai': u['goc'], 'bo': 'trùng lúc với ' + dang['ten']})
                    continue
                u['t'] = dang['t'] + .35
            else:
                ra.pop()
                nhat_ky = [x for x in nhat_ky if not (x.get('bieu_cam') == dang['ten'] and x['t'] == round(dang['t'], 2))]
                dang = ra[-1] if ra else None
        if dang and u['t'] < dang['den']:
            dang['den'] = u['t']
        ra.append(u)
        dang = u
        nhat_ky.append({'t': round(u['t'], 2), 'loai': u['goc'], 'bieu_cam': u['ten'], 'tre': round(u['t'] - u['tsk'], 2), 'manh': round(u['manh'], 2)})
    return ra, nhat_ky


def lo_xo(dich, tan_so, can=.8, dt=1 / FPS):
    """Bám theo đích bằng lò xo có cản: có quán tính, hơi vượt rồi đứng lại. tan_so: số hoặc mảng (N,)."""
    x = np.array(dich[0], float)
    v = np.zeros_like(x)
    ra = np.empty_like(dich, float)
    w = np.broadcast_to(np.asarray(tan_so, float) * 2 * np.pi, (len(dich),))
    for i in range(len(dich)):
        for _ in range(4):
            v += (w[i] ** 2 * (dich[i] - x) - 2 * can * w[i] * v) * dt / 4
            x = x + v * dt / 4
        ra[i] = x
    return ra


def khau_hinh(am_vi, n):
    """[(t0, t1, âm vị IPA, mức)] -> (N,6): há, bè, tròn, khép, răng, lưỡi; trộn với âm bên cạnh."""
    B = {**dict.fromkeys('aăɐæ', (1, .25, 0, 0, .3, .2)), **dict.fromkeys('ɛe', (.62, .8, 0, 0, .7, .3)), **dict.fromkeys('iɪyj', (.26, 1, 0, 0, 1, .2)),
         **dict.fromkeys('ɔo', (.70, 0, .75, 0, 0, .1)), **dict.fromkeys('uʊw', (.30, 0, 1, 0, 0, 0)), **dict.fromkeys('ɯəɤʌ', (.42, .35, 0, 0, .5, .2)),
         **dict.fromkeys('mbpɓ', (0, 0, .1, 1, 0, 0)), **dict.fromkeys('fv', (.10, .2, 0, .5, 1, 0)), **dict.fromkeys('tdɗnlθð', (.24, .3, 0, 0, .7, 1)),
         **dict.fromkeys('szʃʒʂʐcɕʑɹr', (.18, .5, .2, 0, 1, .4)), **dict.fromkeys('kɡɣxŋɲhqʔ', (.34, .2, .1, 0, .3, .1))}
    B['y'] = B['i']
    K = np.zeros((n * 4, 6))
    W = np.zeros(n * 4)
    gon, cho = [], None                                 # dấu nhấn nhập vào âm sau; trường độ và thanh điệu kéo dài âm trước
    for a, b, k, muc in am_vi:
        if k and k[0] in 'ˈˌ':
            cho = a if cho is None else cho
        elif k and k[0] not in B and k not in ' ,.!?^$' and gon:
            gon[-1][1] = b
        else:
            gon.append([a if cho is None else cho, b, k, muc])
            cho = None
    for a, b, k, muc in gon:
        a, b = a - .035, b - .035                       # môi đi trước tiếng một chút như người thật
        q = B.get(k[0]) if k else None
        if q is None:
            continue
        i, j = max(0, int(a * FPS * 4)), max(0, int(a * FPS * 4) + 1, int(b * FPS * 4))
        K[i:j] = np.array(q) * [.45 + .75 * muc, 1, 1, 1, 1, 1]
        W[i:j] = 1
    w = np.hanning(15)                                  # khoảng 0,12 giây: âm sau bắt đầu trước khi âm trước dứt
    w /= w.sum()
    K = np.stack([np.convolve(K[:, c], w, 'same') for c in range(6)], 1)
    W = np.convolve(W, w, 'same')
    return K[::4][:n], W[::4][:n]


def dien(su_kien, kich_ban, am_vi, n, seed, kinh=(.1, .3, .8), mau_mat=(.05, .16, .5), mi=1):
    """Trả (mặt (N,28), người {kênh: (N,)}, nhật ký)."""
    r = np.random.default_rng(seed + 77)
    t = np.arange(n) / FPS
    ds, nhat_ky = chon_phan_ung(su_kien, kich_ban, seed)
    ten = MAT + NGUOI + ['gan']
    dich = np.tile(np.array([GOC.get(k, 0) for k in ten], float), (n, 1))
    toc = np.full(n, 3.0)
    guong = r.choice([-1, 1], len(ds))
    for u, s in zip(ds, guong):
        bc = BIEU_CAM[u['ten']]
        a, b = int(u['t'] * FPS), min(n, int(u['den'] * FPS))
        if b <= a:
            continue
        g = np.array([GOC.get(k, 0) for k in ten], float)
        v = np.array([bc.get(k, 0) for k in ten], float)
        for k in ('ngha', 'xoay', 'lech', 'nghieng_than'):
            v[ten.index(k)] *= s                        # lật trái phải để hai lần cùng cảm xúc không giống hệt nhau
        if s < 0 and u['ten'] in ('kho_hieu', 'dac_y', 'treu_choc'):
            for p, q in (('matT', 'matP'), ('mayT', 'mayP')):
                i, j = ten.index(p), ten.index(q)
                v[i], v[j] = v[j], v[i]
        dich[a:b] = g + (v - g) * u['manh']
        k = a + int(.75 * FPS)                          # há miệng chỉ là phản xạ, sau 0,75 giây thì khép dần để không thành nói không tiếng
        if b > k:
            i = ten.index('ha')
            dich[k:b, i] *= np.linspace(1, .25, b - k).clip(.25) if b - k < 20 else np.r_[np.linspace(1, .25, 20), np.full(b - k - 20, .25)]
        toc[a:a + int(bc['vao'] * FPS * 2) + 2] = np.clip(.42 / bc['vao'], 1.2, 3.4)
        toc[b:b + int(bc['ra'] * FPS * 2)] = np.clip(.42 / bc['ra'], .8, 4)
    X = lo_xo(dich, toc, .78)
    K = {k: X[:, i].copy() for i, k in enumerate(ten)}
    # động tác thừa: mỗi kiểu có khoảng cách riêng, không lặp kiểu vừa dùng
    cuoi, tt = None, 1.2
    while tt < n / FPS - 1:
        q = str(r.choice([x for x in ('dau', 'vai', 'nguoi', 'liec', 'gat') if x != cuoi]))
        cuoi, d, s = q, r.uniform(.5, 1.1), r.choice([-1, 1]) * r.uniform(.6, 1.2)
        g = np.exp(-((t - tt) / (d * .5)) ** 2)
        if q == 'dau':
            K['ngha'] += g * s * .09
            K['xoay'] += g * s * .06
        elif q == 'vai':
            K['nhun'] += g * abs(s) * .30
        elif q == 'nguoi':
            K['nghieng_than'] += g * s * .07
        elif q == 'liec':
            K['nhinx'] += g * s * .8
        else:
            K['cui'] += (g - .5 * np.exp(-((t - tt - d * .6) / (d * .4)) ** 2)) * .10
        tt += r.uniform(1.3, 3.4)
    K['nhinx'] += .10 * np.sin(t * 1.7 + r.uniform(0, 6)) + .06 * np.sin(t * 4.3 + r.uniform(0, 6))
    K['tho'] = np.sin(t * 2 * np.pi * .30 + .5 * np.sin(t * .4)) * (1 + .5 * np.clip(K['than'] * 4, 0, 1))
    # chớp mắt
    tt = r.uniform(.8, 2)
    while tt < n / FPS:
        g = np.exp(-((t - tt) / .055) ** 2)
        K['matT'] *= 1 - .97 * g
        K['matP'] *= 1 - .97 * g
        tt += r.uniform(.25, .4) if r.random() < .15 else r.uniform(1.9, 4.3)
    # lời nói đè lên miệng, vẫn giữ sắc thái của biểu cảm
    V, noi = khau_hinh(am_vi, n)
    for i, k in enumerate(('ha', 'be', 'tron')):
        K[k] = K[k] * (1 - .92 * noi) + V[:, i] * noi * (1 if i else .88 + .20 * np.clip(K['ha'], 0, 1))
    K['ha'] *= 1 - .96 * np.clip(V[:, 3], 0, 1)
    K['rang'] = np.maximum(K['rang'] * (1 - noi), V[:, 4] * noi)
    K['luoi'] = np.maximum(K['luoi'] * (1 - noi), V[:, 5] * noi)
    K['matcuoi'] = (K['matcuoi'] > .5).astype(float)
    K['cui'] += .05 * noi * np.sin(t * 7.1) * np.clip(V[:, 0], 0, 1)
    K['rungy'] = K['rung'] * np.sin(t * 2 * np.pi * 4.6)
    F = np.zeros((n, 28), np.float32)
    for i, k in enumerate(MAT):
        F[:, i] = K[k]
    F[:, 6] = np.clip(F[:, 6], 0, 1.2)
    F[:, 0:2] = np.clip(F[:, 0:2], 0, 1.35)
    for i in (7, 8, 9, 10, 14, 15, 16):
        F[:, i] = np.clip(F[:, i], 0, 1.1)
    F[:, 19] = 0 if kinh is None else 1
    if kinh is not None:
        F[:, 20:23] = kinh
    F[:, 23:26] = mau_mat
    F[:, 26] = mi
    F[:, 27] = np.clip(K['gan'], 0, 1)
    return F, K, nhat_ky, noi
