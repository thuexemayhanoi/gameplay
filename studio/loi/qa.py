"""Chấm một tập bằng số đo trên chính tệp MP4 và dữ liệu chuyển động. Mục nào cần mắt người thì ghi REVIEW, không tự cho điểm.

Điểm cảm quan chỉ xuất hiện khi có phiếu duyệt studio/duyet/<mã>.json do người xem điền, kèm ghi chú và mốc giây.
"""
import json
import struct
import subprocess
from pathlib import Path
import numpy as np
from . import giong, am, kich_ban

NGUONG = 8
DUYET = Path(__file__).resolve().parent.parent / 'duyet'
TIEU_CHI = ['Khẩu hình tiếng Việt', 'Biểu cảm khuôn mặt', 'Chuyển động đầu và cổ', 'Chuyển động thân người', 'Tay và ngón tay', 'Tóc, quần áo, phụ kiện', 'Chuyển động thừa tự nhiên', 'Phản ứng theo gameplay',
            'Nhất quán nhân vật', 'Chất lượng gameplay', 'Kịch bản và tính giải trí', 'Giọng đọc', 'Đồng bộ tiếng và hình', 'Chất lượng render', 'Khả năng tự động hóa']


def probe(f):
    return json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-show_streams', '-show_format', '-of', 'json', str(f)], capture_output=True, text=True, check=True).stdout)


def khung(f, loc, w, h, kenh=3):
    """Giải mã cả tệp qua một bộ lọc nhỏ."""
    o = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-an', '-vf', loc, '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24' if kenh == 3 else 'gray', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(o, np.uint8).reshape(-1, h, w, kenh) if kenh == 3 else np.frombuffer(o, np.uint8).reshape(-1, h, w)


def tung_khung(f, loc, w, h):
    """Như trên nhưng trả lần lượt từng khung: cả tập cỡ 1080 mà nạp một lúc thì hết bộ nhớ."""
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', str(f), '-an', '-vf', loc, '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while len(b := p.stdout.read(w * h * 3)) == w * h * 3:
        yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    if p.wait():
        raise RuntimeError(f'không giải mã được {f}')


def tuong_quan(a, b, toi_da=8):
    """Tương quan tốt nhất và độ lệch (khung); dương là a đi sau b."""
    a, b = (x - x.mean() for x in (a.astype(float), b.astype(float)))
    ra = []
    for d in range(-toi_da, toi_da + 1):
        x, y = (a[d:], b[:len(b) - d]) if d >= 0 else (a[:d], b[-d:])
        ra.append((float((x * y).sum() / max(1e-9, np.sqrt((x ** 2).sum() * (y ** 2).sum()))), d))
    return max(ra)


def _mieng_hinh(f, kieu):
    """Diện tích lòng miệng của nhân vật khối đo trên hình đã nén. Vị trí miệng chiếu từ khối đầu trong tệp cảnh, nên áo, tai nghe hay ghế cùng màu đỏ không lẫn vào."""
    from .khoi import MATVL
    with open(Path(f).parent / ('rong.gpv' if kieu == 'khoi' else 'goc.gpv'), 'rb') as F:
        _, W, H, n, nt, na = struct.unpack('<4s5i', F.read(24))
        F.seek(256, 1)
        for _ in range(na):
            w, h = struct.unpack('<2i', F.read(8))
            F.seek(w * h * 3, 1)
        F.seek(nt * 92, 1)
        vt = np.frombuffer(F.read(8 * n), '<u8')
        u, v = np.meshgrid(np.linspace(-.42, .42, 64), np.linspace(-.20, -.92, 56))
        o = np.stack([u, v, np.ones_like(u)], -1)
        diem = np.zeros((n, 56, 64, 2), np.float32)
        for i in range(n):
            F.seek(int(vt[i]))
            c = np.frombuffer(F.read(64), '<f4')
            k = np.frombuffer(F.read(struct.unpack('<3i', F.read(12))[0] * 92), '<f4').reshape(-1, 23)
            k = k[k[:, 19] == MATVL][0]
            P = (o * k[12:15]) @ k[[0, 1, 2, 4, 5, 6, 8, 9, 10]].reshape(3, 3).T + k[[3, 7, 11]] - c[:3]
            z = c[3:6] - c[:3]
            z = z / np.linalg.norm(z)
            x = np.cross(z, (0, 1, 0))
            x /= np.linalg.norm(x)
            t = H * .5 / np.tan(c[6] * np.pi / 360) / (P @ z)
            diem[i, ..., 0], diem[i, ..., 1] = W / 2 + t * (P @ x), H / 2 - t * (P @ np.cross(x, z))
    if kieu != 'khoi':
        diem *= 248 / W
        W = H = 248
    ra = []
    for k, q in zip(tung_khung(f, 'crop=1080:688:0:0' if kieu == 'khoi' else 'crop=248:248:814:424', W, H), diem):
        x, y = np.round(q[..., 0]).astype(int), np.round(q[..., 1]).astype(int)
        co = (x >= 0) & (x < W) & (y >= 0) & (y < H)
        if kieu != 'khoi':
            co &= (x - 124) ** 2 + (y - 124) ** 2 < 114 ** 2
        r, g, b = np.moveaxis(k[y.clip(0, H - 1), x.clip(0, W - 1)].astype(np.int16), -1, 0)
        ra.append(float((((r - g > 55) & (r - b > 38) & (r > 60)) & co).mean()) if co.mean() > .7 else np.nan)
    ra = np.array(ra)
    co = np.isfinite(ra)
    return np.interp(np.arange(len(ra)), np.flatnonzero(co), ra[co]) if co.any() else np.zeros(len(ra))


def ngoai_khung(phu):
    """Các khung mà mặt MC bị mép hình game cắt hoặc nằm ngoài hình."""
    c, p = phu['cam'].astype(float), phu['dau'].astype(float)
    z = c[:, 3:6] - c[:, :3]
    z /= np.linalg.norm(z, axis=1, keepdims=True)
    x = np.cross(z, (0, 1, 0))
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    d, t = p - c[:, :3], np.tan(c[:, 6] * np.pi / 360)
    sau = (d * z).sum(1)
    px, py = (d * x).sum(1) / sau / t / phu['ti_le'], (d * np.cross(x, z)).sum(1) / sau / t
    return np.flatnonzero((sau < .8) | (np.abs(px) + .31 / sau / t / phu['ti_le'] > 1.02) | (py > 1) | (py < -.95))


def bi_chan(gpv, to=.95):
    """Với từng khung: vật to (nửa cạnh dài nhất từ `to` mét) chắn giữa máy quay và đầu MC hay không. Mặt MC nằm trong khung mà có bức tường đứng trước thì vẫn là hỏng."""
    from .khoi import MATVL
    with open(gpv, 'rb') as F:
        _, _, _, n, nt, na = struct.unpack('<4s5i', F.read(24))
        F.seek(256, 1)
        for _ in range(na):
            w, h = struct.unpack('<2i', F.read(8))
            F.seek(w * h * 3, 1)
        tinh = np.frombuffer(F.read(nt * 92), '<f4').reshape(-1, 23)
        vt, ra = np.frombuffer(F.read(8 * n), '<u8'), np.zeros(n, bool)
        for i in range(n):
            F.seek(int(vt[i]))
            o = np.frombuffer(F.read(64), '<f4')[:3].astype(float)
            k = np.frombuffer(F.read(struct.unpack('<3i', F.read(12))[0] * 92), '<f4').reshape(-1, 23)
            dau = k[(k[:, 19] == MATVL) & (k[:, 20] == 0)][0, [3, 7, 11]].astype(float)
            k = np.concatenate([tinh, k]).astype(float)
            k = k[(k[:, 12:15].max(1) >= to) & (k[:, 12:15].max(1) < 50)]      # trên 50 mét là mặt nước, không phải vật
            R, s = k[:, [0, 1, 2, 4, 5, 6, 8, 9, 10]].reshape(-1, 3, 3), np.maximum(k[:, 12:15], 1e-4)
            p, v = np.einsum('nij,ni->nj', R, o - k[:, [3, 7, 11]]), np.einsum('nij,i->nj', R, dau - o)
            v = np.where(np.abs(v) < 1e-9, 1e-9, v)
            a, b = (-s - p) / v, (s - p) / v
            vao, ra_ = np.minimum(a, b).max(1), np.maximum(a, b).min(1)
            ra[i] = ((vao < ra_) & (ra_ > 0) & (vao < 1 - .75 / np.linalg.norm(dau - o))).any()
    return ra


def kiem(ma, tap, f, n, cau, srt, m, phu, F, K, so_do, nhat_ky, muc, kieu_mc, wav):
    p = probe(f)
    v, a = (next(s for s in p['streams'] if s['codec_type'] == k) for k in ('video', 'audio'))
    T = n / 30
    do, kt, sua = {}, {}, []
    # ---- hình: thông số, đứng hình, đen hình, giật ----
    nho = khung(f, 'scale=72:128', 72, 128, 1).astype(np.int16)
    sai = np.abs(np.diff(nho[:, 47:], axis=0)).mean((1, 2))
    dung_hinh = int((sai < .02).sum())
    den = int((nho.mean((1, 2)) < 8).sum())
    dai_dung = max((len(s) for s in ''.join('1' if x < .02 else '0' for x in sai).split('0')), default=0)
    do['render'] = dict(rong=v['width'], cao=v['height'], fps=v['r_frame_rate'], codec=v['codec_name'], khung=int(v['nb_read_packets']), khung_can=n, khung_giai_ma=len(nho), tieng=a['codec_name'], tan_so=int(a['sample_rate']), khung_trung=dung_hinh, chuoi_dung_hinh_dai_nhat=dai_dung, khung_den=den, mb=round(int(p['format']['size']) / 1e6, 1))
    kt['render'] = dict(kich_thuoc=(v['width'], v['height']) == (1080, 1920), fps30=v['r_frame_rate'] == '30/1', h264=v['codec_name'] == 'h264', du_khung=len(nho) == n, aac48=a['codec_name'] == 'aac' and a['sample_rate'] == '48000', khong_dung_hinh=dai_dung <= 2, khong_den=den == 0)
    # ---- tiếng ----
    q = am.do_am(f)
    lufs, tp = float(q['input_i']), float(q['input_tp'])
    do['am'] = dict(lufs=lufs, dinh_that=tp, lra=float(q['input_lra']))
    kt['am'] = dict(lufs=abs(lufs + 14) <= .7, dinh_duoi_1=tp <= -1.0, thoi_luong_45_60=45 <= T <= 60.01)
    # ---- lời: máy nghe lại từng câu ----
    ds = []
    for i, c in enumerate(cau):
        s = giong.nghe(c['x'])
        e = giong.sai_lech(c['chu'], s)
        ds.append(dict(cau=i, chu=c['chu'], nghe=s, sai=round(e, 3)))
        if e > .36 and len(c['chu']) > 12:
            sua.append(dict(loai='doc_lai', cau=i, sai=round(e, 2)))
    am_tiet = sum(len(c['tu']) for c in cau)
    do['loi'] = dict(sai_trung_binh=round(float(np.average([x['sai'] for x in ds], weights=[len(x['chu']) for x in ds])), 3), sai_lon_nhat=max(x['sai'] for x in ds), tieng_moi_giay=round(am_tiet / sum(c['dai'] for c in cau), 2), phu_loi=round(sum(c['dai'] for c in cau) / T, 2), cac_cau=ds)
    chong = [i for i in range(len(cau) - 1) if cau[i]['t'] + cau[i]['dai'] > cau[i + 1]['t'] + .01]
    kt['loi'] = dict(sai_duoi_20=do['loi']['sai_trung_binh'] < .20, khong_chong_cau=not chong, phu_de_khong_chong=all(srt[i][1] <= srt[i + 1][0] + .001 for i in range(len(srt) - 1)), loi_trong_3_giay_dau=cau[0]['t'] < 1)
    # ---- khẩu hình và đồng bộ: dữ liệu và hình thật ----
    r1, d1 = tuong_quan(F[:, 6], muc)
    im = muc < .03
    do['khau_hinh'] = dict(tuong_quan_du_lieu=round(r1, 2), lech_khung_du_lieu=d1, mieng_mo_khi_im=round(float((F[im, 6] > .5).mean()), 3))
    try:
        mh = _mieng_hinh(f, kieu_mc)
        noi = np.concatenate([np.arange(int(c['t'] * 30), min(n, int((c['t'] + c['dai']) * 30))) for c in cau])
        r2, d2 = tuong_quan(np.convolve(mh, np.ones(3) / 3, 'same')[:n], np.convolve(F[:, 6], np.ones(3) / 3, 'same')[:n])
        do['khau_hinh'].update(tuong_quan_hinh=round(r2, 2), lech_khung_hinh=d2)
    except Exception as e:
        do['khau_hinh']['loi_do_hinh'] = str(e)
        r2, d2 = 0, 99
    # miệng mở theo nguyên âm (a rộng, i hẹp) chứ không theo độ to, nên tương quan với mức giọng có trần khoảng 0,6
    kt['khau_hinh'] = dict(du_lieu_khop=r1 > .36 and abs(d1) <= 2, hinh_khop=r2 > .45 and abs(d2) <= 2)
    # ---- chuyển động nhân vật khối ----
    dau = so_do['dau']
    vt = np.linalg.norm(np.diff(dau, axis=0), axis=1) * 30
    gt = np.linalg.norm(np.diff(dau, 3, axis=0), axis=1)
    cai = [x['bieu_cam'] for x in nhat_ky if 'bieu_cam' in x]
    do['dien'] = dict(so_bieu_cam=len(set(cai)), bieu_cam=sorted(set(cai)), doi_moi_10_giay=round(len(cai) / T * 10, 1), dau_xe_dich_cm=round(float(np.ptp(dau, 0).max() * 100), 1), dau_nhanh_nhat=round(float(vt.max()), 2), giat_lon_nhat=round(float(gt.max()), 4), quay_dau_do=round(float(np.degrees(np.ptp(K['xoay']))), 1), gat_do=round(float(np.degrees(np.ptp(K['cui']))), 1), nghieng_do=round(float(np.degrees(np.ptp(K['ngha']))), 1))
    x = K['ngha'] - K['ngha'].mean()
    tu = np.correlate(x, x, 'full')[n:] / (x ** 2).sum()
    do['dien']['lap_lai'] = round(float(tu[45:min(n - 60, 600)].max()), 2)
    kt['dien'] = dict(du_8_bieu_cam=len(set(cai)) >= 8, khong_giat=gt.max() < .07, khong_lap_chu_ky=do['dien']['lap_lai'] < .6)
    # ---- tay: chạm chuột, phím ----
    lech, hut, tong = [], 0, 0
    for s in (1, -1):
        h = so_do['tay'][s]
        lech.append(np.linalg.norm(h['ban'] - h['nghi'], axis=1)[h['roi'] < .02])
    for k, g in so_do['nhan'].items():
        i = np.flatnonzero((g > .9) & (np.r_[0, g[:-1]] <= .9))
        tong += len(i)
        hut += int((so_do['tay'][1]['roi'][i] > .35).sum())
    do['tay'] = dict(lech_tay_khi_cham_mm=round(float(max(x.max() for x in lech) * 1000), 1), so_lan_nhan=tong, nhan_khi_tay_dang_gio=hut)
    kt['tay'] = dict(bam_sat=do['tay']['lech_tay_khi_cham_mm'] < 25, it_nhan_hut=hut <= max(1, .12 * tong))
    # ---- phản ứng ----
    chinh = [e for e in m.sk if e['loai'] in ('suyt', 'bi_duoi', 'rot', 'thang', 'dich_gia', 'bi_danh', 'ban_rot', 'bay_len', 'bat_ngo')]
    pu = [x for x in nhat_ky if 'tre' in x and x['loai'] != 'loi']
    co = [e for e in chinh if any(-.01 <= x['t'] - e['t'] < .7 for x in pu)]
    tre = [x['tre'] for x in pu]
    do['phan_ung'] = dict(su_kien_chinh=len(chinh), co_phan_ung=len(co), tre_trung_binh=round(float(np.mean(tre)), 2) if tre else None, tre_lon_nhat=max(tre, default=None), bo_vi_nguoi_hoac_nhuong=sum('bo' in x for x in nhat_ky))
    kt['phan_ung'] = dict(du_phan_ung=len(co) >= .7 * len(chinh), tre_hop_ly=bool(tre) and max(tre) < .6)
    # ---- máy quay: MC luôn ở trong hình game ----
    lot = ngoai_khung(phu)
    do['game'] = dict(khung_mat_mc_bi_cat=len(lot), giay=[round(i / 30, 2) for i in lot[:10]])
    kt['game'] = dict(mc_trong_khung=len(lot) <= 2)
    # ---- ảnh MC giữ nguyên người ----
    if kieu_mc == 'anh':
        from PIL import Image
        from .khung_mc import ANH
        goc = np.asarray(Image.open(ANH[tap['bo']]).convert('RGB').crop((0, 0, 1024, 652)).resize((1080, 688), Image.LANCZOS)).astype(int)
        # vùng mặt và thân không bị chữ, góc phản ứng hay đèn đè lên
        x0, y0, w, h = 530, 110, 260, 300
        k = khung(f, f'select=not(mod(n\\,{max(1, n // 12)})),crop={w}:{h}:{x0}:{y0}', w, h).astype(int)
        do['anh_mc'] = dict(sai_khac_trung_binh=round(float(np.abs(k - goc[y0:y0 + h, x0:x0 + w]).mean()), 2), so_khung_so=len(k))
        kt['anh_mc'] = dict(nguoi_trong_anh_khong_doi=do['anh_mc']['sai_khac_trung_binh'] < 4)
    if T > 60:
        sua.append(dict(loai='toc_do', nhan=round(max(.88, 59 / T), 3)))
    elif T < 45:
        sua.append(dict(loai='toc_do', nhan=round(min(1.14, 46 / T), 3)))
    if not kt['am']['lufs']:
        sua.append(dict(loai='am_luong', db=round(-14 - lufs, 1)))
    # ---- bảng 15 tiêu chí ----
    phieu = json.loads((DUYET / f'{ma}.json').read_text('utf-8')) if (DUYET / f'{ma}.json').exists() else {}
    nhom = {0: ['khau_hinh'], 1: ['dien'], 2: ['dien'], 3: ['dien'], 4: ['tay'], 6: ['dien'], 7: ['phan_ung'], 8: ['anh_mc'] if kieu_mc == 'anh' else [], 9: ['game'], 11: ['loi', 'am'], 12: ['khau_hinh'], 13: ['render', 'am']}
    bang = []
    for i, ten in enumerate(TIEU_CHI):
        ks = {f'{g}.{k}': bool(b) for g in nhom.get(i, []) for k, b in kt.get(g, {}).items()}
        hong = [k for k, b in ks.items() if not b]
        d = phieu.get('diem', {}).get(str(i + 1))
        if i in (12, 13):                                                                  # đo được trọn vẹn bằng máy
            diem = 10 - 3 * len(hong)
            tt = 'PASS' if diem >= NGUONG else 'HOLD'
        elif hong:
            diem, tt = None, 'HOLD'
        elif d and d.get('diem') is not None:
            diem, tt = d['diem'], 'PASS' if d['diem'] >= NGUONG else 'HOLD'
        else:
            diem, tt = None, 'REVIEW'
        bang.append(dict(so=i + 1, tieu_chi=ten, trang_thai=tt, diem=diem, khong_dat=hong, ghi_chu=(d or {}).get('ghi_chu', '')))
    thieu = [] if kieu_mc != 'anh' else ['Khung trên là ảnh đứng yên: chưa có clip MC chuyển động (đặt vào mc/%s.mp4)' % ma]
    tt = 'HOLD' if thieu or any(b['trang_thai'] == 'HOLD' for b in bang) else 'REVIEW' if any(b['trang_thai'] == 'REVIEW' for b in bang) else 'PASS'
    return dict(ma=ma, ten=tap['ten'], tep=Path(f).name, kieu_mc=kieu_mc, giay=round(T, 2), ket_luan=tt, ly_do=thieu, doi_tuong_cham='Tiêu chí 1-7 chấm trên nhân vật khối, không phải người trong ảnh', bang=bang, kiem_tra=kt, so_do=do, viec_sua=sua, nguoi_duyet=phieu.get('nguoi_duyet'))
