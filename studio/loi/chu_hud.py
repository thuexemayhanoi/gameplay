"""Lớp chữ và giao diện bằng phụ đề ASS (libass vẽ trong FFmpeg, không cần Canvas). Kèm xuất SRT."""
import numpy as np

G = 688                                              # mép trên của khung game
g_ = lambda t: f'{int(t // 3600)}:{int(t // 60) % 60:02d}:{t % 60:05.2f}'


def m(h, a=0):
    return f'&H{a:02X}{h[5:7]}{h[3:5]}{h[1:3]}&'


def hop(w, h, r):
    c = r * .45
    return (f'm {r} 0 l {w - r} 0 b {w - c:.0f} 0 {w} {c:.0f} {w} {r} l {w} {h - r} b {w} {h - c:.0f} {w - c:.0f} {h} {w - r} {h} '
            f'l {r} {h} b {c:.0f} {h} 0 {h - c:.0f} 0 {h - r} l 0 {r} b 0 {c:.0f} {c:.0f} 0 {r} 0')


class Ass:
    def __init__(s):
        s.L = []

    def d(s, a, b, lop, t):
        if b - a > .005:
            s.L.append(f'Dialogue: {lop},{g_(max(0, a))},{g_(b)},C,,0,0,0,,{t}')

    def hinh(s, a, b, lop, x, y, ve, mau, alpha=0, them=''):
        s.d(a, b, lop, f'{{\\an7\\pos({x:.0f},{y:.0f})\\bord0\\shad0\\1c{m(mau)}\\1a&H{alpha:02X}&{them}\\p1}}{ve}{{\\p0}}')

    def chu(s, a, b, lop, x, y, co, t, mau='#ffffff', vien='#14121a', dv=.11, an=5, them=''):
        s.d(a, b, lop, f'{{\\an{an}\\pos({x:.0f},{y:.0f})\\fs{co}\\bord{co * dv:.1f}\\shad0\\1c{m(mau)}\\3c{m(vien)}{them}}}{t}')

    def ghi(s, tep):
        tep.write_text('[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n'
                       'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n'
                       'Style: C,Baloo Studio,60,&H00FFFFFF,&H00FFFFFF,&H001A1214,&H00000000,0,0,0,0,100,100,0,0,1,6,0,5,0,0,0,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n' + '\n'.join(s.L) + '\n', 'utf-8')


def cum_chu(c, toi_da=5):
    """Chia câu thành cụm tối đa 5 tiếng, ưu tiên ngắt ở dấu câu, không để cụm cụt một tiếng."""
    ra, d = [], []
    for i, w in enumerate(c['tu']):
        d.append(w)
        if len(d) >= toi_da or (w[2][-1] in ',.!?…' and len(d) >= 3) or i == len(c['tu']) - 1:
            ra.append(d)
            d = []
    if len(ra) > 1 and len(ra[-1]) < 2:
        x = ra.pop()
        ra[-1] += x
    return ra


CHAT = {  # lời bình dựng sẵn theo sự kiện, tên người xem là nhân vật hư cấu
    'bat_dau': ['Nay có trà sữa chưa chị?', 'Trả nợ đi chị ơi!', 'Em ngồi hóng rớt nè', 'Hôm nay chắc thắng!'], 'bi_duoi': ['CHẠY ĐI CHỊ ƠI', 'Nó tới nó tới kìa', 'Đừng quay lại nhìn!'], 'suyt': ['Hú hồn chim én', 'Tim em rớt trước rồi', 'Sát quá trời luôn'],
    'ban_rot': ['Bi ơi là Bi', 'Ủa bay đâu rồi', 'Tội quá mà mắc cười'], 'dich_gia': ['Biết ngay mà', 'Lừa nhau hả trời', 'Khóc thay chị'], 'rot': ['Ơ kìa', 'Thêm một ly nữa nha', 'Ghi sổ ghi sổ'], 'thang': ['Đỉnh quá chị ơi', 'Trà sữa đâu?', 'Lần đầu thấy chị thắng'],
    'bi_danh': ['Đau giùm luôn á', 'Cửa kia mà chị', 'Em nói cửa hai rồi'], 'bat_ngo': ['Cái gì vậy trời', 'Ủa sao có con này', 'Hộp này có độc'], 'bay_len': ['Cho em đi với', 'Cao dữ vậy', 'Chụp hình lẹ'], 'nhat': ['Xu này mua được mấy ly?', 'Giàu rồi!'], 'dung_yen': ['Đừng nhúc nhích!', 'Nín thở chung nè'], 'chon': ['Cửa một!', 'Cửa hai đi chị!'], 'ne': ['Né mượt quá', 'Hay dữ']}
TEN = ['Bé Na', 'Gà Con', 'Tí Sún', 'Mèo Lười', 'Cún Bông', 'Bắp Rang', 'Út Ráng', 'Sóc Nâu', 'Khoai Lang', 'Chè Bưởi']


def hud(tap, man, n, cau, muc, tep, ten_mc, co_chat=True, seed=1):
    r = np.random.default_rng(seed)
    T = n / 30
    a = Ass()
    # ---- khung MC: bảng tên, cột sóng giọng, sổ nợ, khung chat ----
    a.hinh(0, T, 1, 26, 24, hop(410, 64, 32), '#14121a', 70)
    a.hinh(0, T, 2, 37, 34, hop(44, 44, 22), '#ff5da8')
    a.hinh(0, T, 3, 53, 41, hop(12, 20, 6), '#ffffff')
    a.hinh(0, T, 3, 50, 64, hop(18, 5, 2), '#ffffff')
    co = 38
    a.chu(0, T, 3, 92, 57, co, ten_mc, an=4, dv=0)
    for i in range(0, n, 2):
        v = muc[i:i + 2].mean()
        ve = ' '.join(f"m {k * 11} {32 - h} l {k * 11 + 7} {32 - h} l {k * 11 + 7} {32 + h} l {k * 11} {32 + h}" for k in range(7) for h in [3 + 20 * v * (1 - .16 * abs(k - 3)) * (.75 + .25 * np.sin(i * .9 + k * 2))])
        a.hinh(i / 30, (i + 2) / 30, 3, 346, 24, ve, '#ffe14a' if v > .06 else '#b1a8aa')
    no, cuoi = tap['no_truoc'], cau[-1]['t'] + .2 if cau else T - 2
    def so_no(x, y, v, ta, tb, doi=False):
        a.hinh(ta, tb, 1, x, y, hop(262, 64, 32), '#ff4d6a' if doi else '#14121a', 10 if doi else 70)
        a.hinh(ta, tb, 3, x + 20, y + 14, 'm 3 8 l 27 8 l 23 38 l 7 38', '#e0a878')
        a.hinh(ta, tb, 3, x + 18, y + 9, hop(34, 6, 3), '#ffffff')
        a.hinh(ta, tb, 3, x + 37, y + 0, 'm 0 0 l 5 0 l 1 12 l -3 12', '#ff5d8a')
        a.chu(ta, tb, 3, x + 64, y + 35, 46, f'NỢ: {v} LY', an=4, dv=0, them='\\fscx118\\fscy118\\t(0,260,\\fscx100\\fscy100)' if doi else '')
    so_no(792, 24, no, 0, cuoi)
    so_no(792, 24, tap['no_sau'], cuoi, T, True)
    if co_chat:
        tt_, mau_t = -9, ['#ffb3d1', '#9fd8ff', '#ffe08a', '#b9f0b0', '#d6bcff']
        dung_ = set()
        for e in man.sk:
            if e['loai'] not in CHAT or e['t'] - tt_ < 3.0 or e['t'] + .9 > T - 1.5:
                continue
            ds = [c for c in CHAT[e['loai']] if c not in dung_]
            if not ds:
                continue
            c = str(r.choice(ds)); dung_.add(c)
            ten = TEN[int(r.integers(len(TEN)))]
            x0, y0, t0, t1 = 26, 108, e['t'] + .75, e['t'] + 3.6
            w = int(max(len(c), len(ten)) * 15.5 + 48)
            an = f'\\move({x0 - 60},{y0},{x0},{y0},0,160)\\fad(120,200)'
            a.d(t0, t1, 1, f'{{\\an7{an}\\bord0\\shad0\\1c{m("#14121a")}\\1a&H46&\\p1}}{hop(w, 86, 22)}{{\\p0}}')
            a.d(t0, t1, 3, f'{{\\an7\\move({x0 - 38},{y0 + 9},{x0 + 22},{y0 + 9},0,160)\\fad(120,200)\\fs26\\bord0\\shad0\\1c{m(mau_t[int(r.integers(5))])}}}{ten}')
            a.d(t0, t1, 3, f'{{\\an7\\move({x0 - 38},{y0 + 38},{x0 + 22},{y0 + 38},0,160)\\fad(120,200)\\fs33\\bord0\\shad0\\1c{m("#ffffff")}}}{c}')
            tt_ = e['t']
    # ---- đường phân cách ----
    a.hinh(0, T, 4, 0, G - 4, 'm 0 0 l 1080 0 l 1080 8 l 0 8', '#ffffff')
    # ---- thanh tiến độ, xu, đồng hồ ----
    Y = G + 164
    a.hinh(0, T, 4, 196, Y, hop(420, 38, 19), '#14121a', 90)
    a.chu(0, T, 5, 36, Y + 21, 42, 'TẬP ' + str(int(tap['ma'])), an=4, dv=.12)
    z = np.maximum.accumulate(man.z_khung) / max(1, man.z_khung.max())
    for i in range(0, n, 3):
        w = max(26, 408 * z[i])
        a.hinh(i / 30, min(T, (i + 3) / 30), 5, 202, Y + 6, hop(round(w), 26, 13), '#3ddc84')
        a.hinh(i / 30, min(T, (i + 3) / 30), 6, 202 + w - 30, Y + 2, hop(34, 34, 17), '#ffe14a')
    a.hinh(0, T, 4, 864, Y - 10, hop(180, 56, 28), '#14121a', 90)
    a.hinh(0, T, 5, 874, Y - 4, hop(44, 44, 22), '#ffc62e')
    a.hinh(0, T, 6, 882, Y + 4, hop(28, 28, 14), '#fff0a0')
    moc = [0.] + sorted(t for t, _ in man.xu) + [T]
    for i, (p, q) in enumerate(zip(moc, moc[1:])):
        a.chu(p, q, 6, 978, Y + 20, 50, str(i * 10), dv=0, mau='#ffe9a0', them='\\fscx135\\fscy135\\t(0,160,\\fscx100\\fscy100)' if i else '')
    for s in range(int(T) + 1):
        a.chu(s, min(T, s + 1), 5, 954, Y + 82, 38, f'0:{s:02d}', dv=.13)
    # ---- phím ----
    VT = {'W': (112, 800, 70), 'A': (36, 876, 70), 'S': (112, 876, 70), 'D': (188, 876, 70), 'SPACE': (36, 952, 222)}
    nhan = {k: [] for k in VT}
    for t, k, d in man.phim:
        if k in nhan:
            nhan[k].append((t, t + max(.12, d)))
    nhan['W'] = man.chay_khoang
    for k, (x, y, w) in VT.items():
        y += G
        a.hinh(0, T, 4, x, y + 8, hop(w, 64, 16), '#14121a', 64)
        ds, q = sorted((max(0, p), min(T, e)) for p, e in nhan[k]), 0.
        for p, e in ds + [(T, T)]:
            if p > q:
                a.hinh(q, p, 5, x, y, hop(w, 62, 16), '#ffffff', 30)
                a.chu(q, p, 6, x + w / 2, y + 33, 36, 'NHẢY' if k == 'SPACE' else k, '#14121a', dv=0)
            if e > max(p, q):
                a.hinh(max(p, q), e, 5, x, y + 7, hop(w, 62, 16), '#ffe14a')
                a.chu(max(p, q), e, 6, x + w / 2, y + 40, 36, 'NHẢY' if k == 'SPACE' else k, '#14121a', dv=0)
            q = max(q, e)
    # ---- chữ bật ----
    cuoi_ = -9
    for t0, t1, s, mau in sorted(man.chu):
        if t0 < cuoi_ - .05:
            continue
        cuoi_ = t1
        co = int(min(150, 900 / max(1, len(s)) * 1.75))
        goc = float(r.uniform(-5, 5))
        A = f'\\frz{goc:.1f}\\fscx150\\fscy150\\t(0,120,\\fscx94\\fscy94)\\t(120,220,\\fscx100\\fscy100)\\fad(0,90)'
        a.chu(t0, t1, 7, 548, G + 388, co, s, '#14121a', '#14121a', .24, them=A)
        a.chu(t0, t1, 8, 540, G + 378, co, s, mau, '#ffffff', .11, them=A)
    # ---- phụ đề: tiếng đang nói màu vàng ----
    srt = []
    for i, c in enumerate(cau):
        cs = cum_chu(c)
        for j, q in enumerate(cs):
            t0 = c['t'] + q[0][0] - .04
            het = c['t'] + cs[j + 1][0][0] - .04 if j + 1 < len(cs) else min(c['t'] + c['dai'] + .22, cau[i + 1]['t'] - .04 if i + 1 < len(cau) else T)
            s = ' '.join(w[2] for w in q)
            co = min(86, int(1500 / max(1, len(s)) * 1.18 + 14))
            for k, w in enumerate(q):
                x = t0 if k == 0 else c['t'] + w[0]
                y = c['t'] + q[k + 1][0] if k + 1 < len(q) else het
                chu = ' '.join(f"{{\\1c{m('#ffe14a')}}}{v[2]}{{\\1c{m('#ffffff')}}}" if h == k else v[2] for h, v in enumerate(q))
                a.chu(x, y, 9, 540, G + 78, co, chu, dv=.13)
            srt.append((t0, het, s))
    a.ghi(tep)
    return srt


def ghi_srt(srt, tep):
    f = lambda t: f'{int(t // 3600):02d}:{int(t // 60) % 60:02d}:{int(t) % 60:02d},{int(round((t % 1) * 1000)) % 1000:03d}'
    tep.write_text('\n'.join(f'{i}\n{f(max(0, a))} --> {f(b)}\n{s}\n' for i, (a, b, s) in enumerate(srt, 1)), 'utf-8')
