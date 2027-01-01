"""Dây chuyền một tập: kịch bản -> giọng -> mốc -> phản ứng -> cảnh -> hình -> tiếng -> chữ -> ghép -> QA -> tự sửa -> thumbnail -> SEO.

Mỗi chặng ghi dấu vào build/<mã>/trang-thai.json; chạy lại thì chặng nào không đổi được bỏ qua, khung hình nối tiếp theo khúc 120 khung.
"""
import hashlib
import json
import os
import resource
import shutil
import subprocess
import time
from pathlib import Path
import numpy as np
from . import kich_ban, canh_game, canh_ban, phan_ung, am, chu_hud, khung_mc, nhan_vat, qa, seo
from .khoi import mau, muot

STUDIO = Path(__file__).resolve().parent.parent
GOC = STUDIO.parent
BUILD = Path(os.environ.get('STUDIO_BUILD', GOC / 'build'))
KHUC = 120


def cau_hinh():
    return json.loads((STUDIO / 'cau-hinh.json').read_text('utf-8'))


def _thuan(v):
    """Số và bool của numpy sang kiểu thường để ghi JSON."""
    return v.item() if hasattr(v, 'item') else str(v)


def bam(*x):
    h = hashlib.sha1()
    for q in x:
        h.update(q if isinstance(q, bytes) else Path(q).read_bytes() if isinstance(q, Path) else json.dumps(q, sort_keys=True, default=float, ensure_ascii=False).encode())
    return h.hexdigest()[:16]


def may_dung():
    """Biên dịch máy dựng nếu mã nguồn đổi."""
    src = STUDIO / 'may/dung.cpp'
    ra = BUILD / f'dung-{bam(src)}'
    if not ra.exists():
        BUILD.mkdir(parents=True, exist_ok=True)
        subprocess.run(['g++', '-O3', '-ffast-math', '-march=native', '-fopenmp', '-std=c++17', str(src), '-o', str(ra) + '.t'], check=True)
        os.replace(str(ra) + '.t', ra)
    return ra


class So:
    """Sổ trạng thái của một tập."""

    def __init__(s, d):
        s.f = d / 'trang-thai.json'
        s.d = json.loads(s.f.read_text('utf-8')) if s.f.exists() else {'chang': {}}

    def can(s, k, ma, *tep):
        q = s.d['chang'].get(k)
        return not (q and q['ma'] == ma and all(Path(t).exists() for t in tep))

    def xong(s, k, ma, giay, **them):
        s.d['chang'][k] = dict(ma=ma, giay=round(giay, 1), luc=time.strftime('%F %T'), **them)
        t = s.f.with_suffix('.t')
        t.write_text(json.dumps(s.d, ensure_ascii=False, indent=1), 'utf-8')
        os.replace(t, s.f)


def dung_hinh(gpv, n, W, H, d, ten, ma, in_=print):
    """Dựng hình theo khúc; khúc đã có và đúng mã thì dùng lại."""
    may, q = may_dung(), d / ten
    q.mkdir(exist_ok=True)
    for f in q.glob('*.mkv'):
        if ma not in f.name:
            f.unlink()
    ds = []
    for i, a in enumerate(range(0, n, KHUC)):
        b = min(n, a + KHUC)
        f = q / f'{i:03d}-{ma}.mkv'
        ds.append(f)
        if f.exists():
            continue
        t0 = time.time()
        p = subprocess.Popen([str(may), str(gpv), str(a), str(b - a)], stdout=subprocess.PIPE)
        r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-s', f'{W}x{H}', '-pix_fmt', 'rgb24', '-framerate', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '9', '-pix_fmt', 'yuv420p', '-f', 'matroska', str(f) + '.t'], stdin=p.stdout)
        if p.wait() or r.returncode:
            raise RuntimeError(f'{ten} khúc {i} dựng lỗi')
        os.replace(str(f) + '.t', f)
        in_(f'  {ten} {b}/{n} khung, {(b - a) / (time.time() - t0):.1f} khung/giây')
    (q / 'ds.txt').write_text(''.join(f"file '{f.name}'\n" for f in ds))
    return q / 'ds.txt'


def phong_dien(m, n, cau, tap, seed):
    """Reaction Engine cho MC khối và mọi kênh bàn stream."""
    av = [(c['t'] + a, c['t'] + b, k, .85) for c in cau for a, b, k in c['am_vi']]
    nen = [(c['t'], c['cam'], c['t'] + c['dai']) for c in cau]
    return phan_ung.dien(m.sk, nen, av, n, seed, mau(nhan_vat.BO_DO[tap['bo']]['kinh']))


def cu_chi(nhat_ky, n):
    """Tay rời bàn phím khi cảm xúc đủ mạnh; biết nhường lúc đang phải bấm phím."""
    t = np.arange(n) / 30
    c = {k: np.zeros(n) for k in ('mung', 'om_ma', 'nhun')}
    for e in nhat_ky:
        k = {'mung_thang': 'mung', 'phan_khich': 'mung' if e['loai'] in ('thang', 'bay_len') else None, 'hoang_hot': 'om_ma' if e['loai'] in ('rot', 'dich_gia', 'suyt') else None, 'ha_mieng': 'om_ma' if e['loai'] in ('rot', 'dich_gia') else None,
             'bat_luc': 'nhun', 'kho_hieu': 'nhun' if e['loai'] != 'loi' else None}.get(e.get('bieu_cam'))
        if k and 'tre' in e:
            d = {'mung': 1.3, 'om_ma': .8, 'nhun': 1.1}[k]
            c[k][(t >= e['t']) & (t < e['t'] + d)] = 1
    return c


def chay(ma, kieu_mc=None, in_=print, sua=None, lam_lai=False):
    """Làm trọn một tập. Trả đường dẫn MP4 và báo cáo QA."""
    t_dau = time.time()
    tap = next(t for t in kich_ban.doc_kich_ban() if t['ma'] == ma)
    ch = cau_hinh()
    d = BUILD / ma
    if lam_lai and d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True, exist_ok=True)
    so = So(d)
    sua = sua or so.d.get('sua') or {'lan': {}, 'cham': 1.06, 'db': 0.0}
    so.d['sua'] = sua
    seed = kich_ban.hat_giong(tap)
    clip = GOC / ch['thu_muc_clip'] / f'{ma}.mp4'
    kieu_mc = kieu_mc or ('clip' if clip.exists() else ch['kieu_mc'])
    ma_nguon = bam(*(STUDIO / 'loi' / f for f in ('khoi.py', 'man.py', 'canh_game.py', 'canh_ban.py', 'chu_de.py', 'nhan_vat.py', 'phan_ung.py', 'kich_ban.py', 'giong.py')))
    # 1-3. giọng, mốc, phản ứng (nhanh nên luôn tính lại; giọng có cache riêng theo câu)
    t0 = time.time()
    m, n, cau = kich_ban.xep(tap, BUILD / 'giong', {int(k): v for k, v in sua['lan'].items()}, sua['cham'])
    F, K, nhat_ky, _ = sk = phong_dien(m, n, cau, tap, seed)
    so.xong('kich_ban', bam(tap, sua), time.time() - t0, khung=n, giay_phim=round(n / 30, 2))
    (d / 'su-kien.json').write_text(json.dumps(dict(ma=ma, giay=n / 30, su_kien=m.sk, phim=[dict(t=round(float(a), 3), phim=k, giu=round(float(g), 2)) for a, k, g in sorted(m.phim)], phan_ung=nhat_ky,
                                                    loi=[dict(t=round(c['t'], 3), den=round(c['t'] + c['dai'], 3), chu=c['chu'], cam=c['cam']) for c in cau]), ensure_ascii=False, indent=1), 'utf-8')
    # 4. cảnh game và góc phản ứng
    may_dung()
    mg = bam(tap, sua, ma_nguon, STUDIO / 'may/dung.cpp')
    t0 = time.time()
    gpv = d / 'game.gpv'
    phu = canh_game.dung(m, n, tap['bo'], sk, gpv, seed=seed)
    m.z_khung = phu['P'][:, 2]
    chay_ = np.isin(phu['kieu'], ['chay', 'so', 'nhay', 'thang_bang'])
    gio = np.flatnonzero(np.diff(np.r_[0, chay_.astype(int), 0]))
    m.chay_khoang = [(a / 30, b / 30) for a, b in zip(gio[::2], gio[1::2])]
    xl = np.interp(np.arange(n) / 30, np.arange(n) / 30, -np.gradient(muot(phu['P'][:, 0], 9)) * 30 / 3)
    nhin = np.zeros(n)
    for c in cau:
        if c['cam'] not in ('tap_trung', 'cang_thang', 'hoang_hot', 'so_hai'):
            nhin[int(c['t'] * 30):int((c['t'] + c['dai']) * 30)] = 1
    ne = np.zeros(n)
    for e in m.sk:
        if e['loai'] in ('ne', 'suyt'):
            a = int((e['t'] + .05) * 30)
            ne[a:a + 11] = .65 * (1 if int(e['t'] * 10) % 2 else -1)
    phim = m.phim + [(a + .02, 'W', max(.1, b - a - .05)) for a, b in m.chay_khoang]
    goc = d / 'goc.gpv'
    so_do = canh_ban.dung(goc, n, tap['bo'], F, K, phim, xl, 300, 300, 'goc', cu_chi(nhat_ky, n), nhin, ne=ne)
    so.xong('canh', mg, time.time() - t0)
    # 5. hình
    t0 = time.time()
    co_san = len(list((d / 'game').glob(f'*{mg}*.mkv'))) if (d / 'game').exists() else 0
    dsg = dung_hinh(gpv, n, 1080, 1232, d, 'game', mg, in_)
    if so.can('hinh_game', mg):
        so.xong('hinh_game', mg, time.time() - t0, khuc_dung_lai=co_san)
    t0 = time.time()
    muc = None
    # 6. tiếng
    wav, mw = d / 'tieng.wav', bam(tap, sua, ma_nguon, STUDIO / 'loi/am.py')
    if so.can('tieng', mw, wav, d / 'muc.npy'):
        muc = am.tron(m, n, cau, phu, wav, seed, sua['db'])
        np.save(d / 'muc.npy', muc)
        so.xong('tieng', mw, time.time() - t0)
    muc = np.load(d / 'muc.npy')
    # 7. khung MC
    t0 = time.time()
    if kieu_mc == 'anh':
        tren, mt = d / 'mc-anh.mp4', bam(mg, STUDIO / 'loi/khung_mc.py', khung_mc.ANH[tap['bo']], 'anh')
        if so.can('khung_mc', mt, tren):
            khung_mc.ve_anh(tap['bo'], n, m.sk, muc, tren)
            so.xong('khung_mc', mt, time.time() - t0, kieu='anh')
        vao, loc_tren = ['-i', str(tren)], '[1:v]null[t]'
    elif kieu_mc == 'clip':
        vao, loc_tren = ['-i', str(clip)], f'[1:v]scale=1080:688:force_original_aspect_ratio=increase,crop=1080:688,fps=30,tpad=stop_mode=clone:stop_duration=90,setsar=1[t]'
        so.xong('khung_mc', bam(clip), 0, kieu='clip')
    else:
        rong = d / 'rong.gpv'
        canh_ban.dung(rong, n, tap['bo'], F, K, phim, xl, 1080, 688, 'rong', cu_chi(nhat_ky, n), nhin, ne=ne)
        dst = dung_hinh(rong, n, 1080, 688, d, 'rong', mg, in_)
        vao, loc_tren = ['-f', 'concat', '-safe', '0', '-i', str(dst)], '[1:v]null[t]'
        so.xong('khung_mc', mg, time.time() - t0, kieu='khoi')
    # 8. chữ
    ass = d / 'chu.ass'
    srt = chu_hud.hud(tap, m, n, cau, muc, ass, ch['ten_mc'], ch['chat'], seed)
    chu_hud.ghi_srt(srt, d / f'{ma}.srt')
    # 9. ghép
    t0 = time.time()
    ra = d / f'{ma}{"" if kieu_mc == "anh" else "-" + kieu_mc}.mp4'
    mm = bam(mg, mw, kieu_mc, ass, STUDIO / 'loi/day_chuyen.py', clip if kieu_mc == 'clip' else b'')
    if so.can('ghep-' + kieu_mc, mm, ra):
        deu = 'settb=1/30,setpts=N'                        # đánh số khung lại từ đầu: các nguồn lệch mốc mili giây không làm lặp khung
        loc = [loc_tren, f'[t]{deu}[t1]', f'[0:v]{deu}[g1]', '[t1][g1]vstack=inputs=2:shortest=1[v0]']
        cuoi, them = '[v0]', []
        if kieu_mc != 'khoi' and ch['goc_phan_ung']:
            dsq = dung_hinh(goc, n, 300, 300, d, 'goc', mg, in_)
            mat_na = d / 'tron.png'
            _mat_na_tron(mat_na, 300, 248)
            them = ['-f', 'concat', '-safe', '0', '-i', str(dsq), '-loop', '1', '-framerate', '30', '-i', str(mat_na)]
            loc += [f'[3:v]{deu},scale=248:248:flags=lanczos,format=rgba[q]', f'[4:v]{deu},split[m1][m2]', '[m1]crop=248:248:0:0,format=gray[mk]', '[q][mk]alphamerge[qa]', '[m2]crop=248:248:248:0,format=rgba,colorkey=0x00ff00:0.3:0.1[vien]', '[v0][qa]overlay=814:424:shortest=1[v1]', '[v1][vien]overlay=814:424:shortest=1[v2]']
            cuoi = '[v2]'
        loc.append(f"{cuoi}ass='{ass}':fontsdir='{STUDIO / 'chu'}',format=yuv420p[v]")
        tam = ra.with_suffix('.t.mp4')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(dsg), *vao, '-i', str(wav), *them, '-filter_complex', ';'.join(loc), '-map', '[v]', '-map', '2:a', '-frames:v', str(n), '-r', '30', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(ch['crf']), '-profile:v', 'high',
                        '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-metadata', f"title={tap['ten']}", '-metadata', 'comment=Giọng đọc và hình ảnh tạo bằng máy (AI)', str(tam)], check=True)
        os.replace(tam, ra)
        so.xong('ghep-' + kieu_mc, mm, time.time() - t0)
    # 10. QA
    bc = qa.kiem(ma, tap, ra, n, cau, srt, m, phu, F, K, so_do, nhat_ky, muc, kieu_mc, wav)
    # 11. thumbnail và SEO
    seo.thumbnail(tap, m, n, d, d / f'{ma}.jpg', GOC, ra)
    (d / f'{ma}.json').write_text(json.dumps(seo.sieu_du_lieu(tap, n / 30, cau, bc), ensure_ascii=False, indent=1), 'utf-8')
    bc['may'] = dict(giay_chay=round(time.time() - t_dau, 1), ram_dinh_mb=round(max(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss) / 1024), nhan_cpu=os.cpu_count(), chang={k: v['giay'] for k, v in so.d['chang'].items()})
    (d / ('qa.json' if kieu_mc == 'anh' else f'qa-{kieu_mc}.json')).write_text(json.dumps(bc, ensure_ascii=False, indent=1, default=_thuan), 'utf-8')
    return ra, bc


def _mat_na_tron(tep, _, s):
    from PIL import Image, ImageDraw
    k = 4
    a = Image.new('RGB', (s * 2 * k, s * k), (0, 255, 0))
    d = ImageDraw.Draw(a)
    d.rectangle((0, 0, s * k, s * k), fill=(0, 0, 0))
    d.ellipse((4 * k, 4 * k, (s - 4) * k, (s - 4) * k), fill=(255, 255, 255))
    d.ellipse((s * k + 3 * k, 3 * k, (2 * s - 3) * k, (s - 3) * k), outline=(255, 255, 255), width=8 * k)
    a.resize((s * 2, s), Image.LANCZOS).save(tep)


def tu_sua(ma, kieu_mc=None, vong=3, in_=print):
    """Chạy, chấm, sửa đúng chỗ hỏng rồi chạy lại. Chỉ chặng bị ảnh hưởng mới dựng lại."""
    for i in range(vong):
        ra, bc = chay(ma, kieu_mc, in_)
        v = bc['viec_sua']
        if not v or i == vong - 1:
            bc['vong_sua'] = i
            return ra, bc
        d = BUILD / ma
        so = So(d)
        s = so.d['sua']
        for q in v:
            in_('  tự sửa:', q)
            if q['loai'] == 'doc_lai':
                s['lan'][str(q['cau'])] = s['lan'].get(str(q['cau']), 0) + 1
            elif q['loai'] == 'toc_do':
                s['cham'] = round(s['cham'] * q['nhan'], 3)
            elif q['loai'] == 'am_luong':
                s['db'] = round(s['db'] + q['db'], 1)
        so.d['sua'] = s
        so.f.write_text(json.dumps(so.d, ensure_ascii=False, indent=1), 'utf-8')
