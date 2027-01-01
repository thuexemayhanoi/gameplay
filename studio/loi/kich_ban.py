"""Đọc kich-ban.txt, xếp mốc thời gian theo độ dài giọng thật, chạy các mô-đun để ra Event Timeline."""
import hashlib
from pathlib import Path
import numpy as np
from . import man, giong
from .phan_ung import BIEU_CAM
from .chu_de import CHU_DE
from .nhan_vat import BO_DO

TEP = Path(__file__).resolve().parent.parent / 'kich-ban.txt'
# câu thứ hai bắt đầu bao lâu sau sự kiện
TRE = {'gia': 1.62, 'rot': 1.48, 'cua': .68, 'canh': .45, 'hop': .55, 'bong': .30, 'quai': .30, 'dang': .35, 'xu': .32, 'bd': .25, 'ket': .1, 'dich': .30}


def doc_kich_ban(tep=TEP):
    ds, cur = [], None
    for so, d in enumerate(Path(tep).read_text('utf-8').splitlines(), 1):
        d = d.strip()
        if not d or d.startswith('//'):
            continue
        if d.startswith('#'):
            ma, ten, cd, bo, no = [x.strip() for x in d[1:].split('|')]
            a, b = (int(x) for x in no.split('>'))
            cur = dict(ma=ma, ten=ten, chu_de=cd, bo=bo, no_truoc=a, no_sau=b, nhip=[], twist='', kieu='')
            assert cd in CHU_DE and bo in BO_DO, f'dòng {so}: sai chủ đề hoặc bộ đồ'
            ds.append(cur)
        elif d.startswith(('twist:', 'loai:')):
            k, v = d.split(':', 1)
            cur['twist' if k == 'twist' else 'kieu'] = v.strip()
        else:
            p = [x.strip() for x in d.split('|')] + [''] * 4
            ten, _, a = p[0].partition(':')
            assert ten in man.MO_DUN, f'dòng {so}: không có mô-đun {ten}'
            for c in (p[1], p[3]):
                assert not c or c in BIEU_CAM, f'dòng {so}: không có biểu cảm {c}'
            cur['nhip'].append(dict(mo=ten, a=a, cam1=p[1], loi1=p[2], cam2=p[3], loi2=p[4]))
    return ds


def hat_giong(tap):
    return int(hashlib.sha1(tap['ma'].encode()).hexdigest()[:6], 16)


def xep(tap, kho_giong, lan=None, cham=1.0, dich=52.0):
    """Xếp mốc rồi tự chỉnh quãng nghỉ giữa các nhịp để cả tập dài khoảng dich giây, không phải bóp giọng."""
    gian, ra = .8, None
    for _ in range(5):
        ra = _xep(tap, kho_giong, lan, cham, gian)
        T = ra[1] / man.FPS
        moi = float(np.clip(gian + (dich - T) / len(tap['nhip']), 0, 1.7))
        if abs(T - dich) < .6 or abs(moi - gian) < .02:
            break
        gian = moi
    ra[0].gian = round(gian, 3)
    return ra


def _xep(tap, kho_giong, lan, cham, gian):
    """Trả (Man, số khung, câu thoại [{t, chu, cam, ...giọng}]). gian: giây nghỉ thêm mỗi nhịp, 40% trước và 60% sau sự kiện."""
    lan = lan or {}
    m = man.Man(tap['chu_de'], hat_giong(tap))
    m.moc_vao, cau, ts = [], [], 0.
    def noi(t, chu, cam):
        g = giong.doc(chu, cam, kho_giong, lan.get(len(cau), 0), cham)
        cau.append(dict(t=t, chu=chu, cam=cam, **g))
        return t + g['dai']
    for i, b in enumerate(tap['nhip']):
        truoc, sau = man.TOI_THIEU.get(b['mo'] + ':' + b['a']) or man.TOI_THIEU[b['mo']]
        dau = ts + (.30 if i == 0 else .10)
        if cau:
            dau = max(dau, cau[-1]['t'] + cau[-1]['dai'] + .12)
        xong = noi(dau, b['loi1'], b['cam1']) if b['loi1'] else ts
        te = max(ts + truoc, xong + .10 + .4 * gian)
        tk = te + sau
        if b['loi2']:
            d2 = max(te + TRE.get(b['mo'], .38), xong + .12)
            tk = max(tk, noi(d2, b['loi2'], b['cam2'] or b['cam1']) + .05 + .6 * gian)
        m.moc_vao.append(ts)
        m.nhip_ten = b['mo']
        man.MO_DUN[b['mo']](m, ts, te, tk, b['a'])
        if m.khoa[-1][0] > tk + .03:
            raise ValueError(f"{tap['ma']} nhịp {i + 1} ({b['mo']}:{b['a']}) tràn {m.khoa[-1][0] - tk:.2f} giây")
        m.t = ts = tk
    n = int(round((ts + .55) * man.FPS))
    m.sk.sort(key=lambda e: e['t'])
    return m, n, cau
