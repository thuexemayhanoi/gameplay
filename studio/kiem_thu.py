#!/usr/bin/env python3
"""Kiểm thử của xưởng: kịch bản, mốc thời gian, Reaction Engine, máy dựng. Giọng giả nên không cần mạng hay model."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
TAM = tempfile.TemporaryDirectory()
os.environ.setdefault('STUDIO_BUILD', TAM.name)
from loi import canh_ban, canh_game, day_chuyen, giong, kich_ban, man, nhan_vat, phan_ung, qa   # noqa: E402
from loi.khoi import mau                                                                         # noqa: E402


def giong_gia(chu, cam, kho, lan=0, cham=1.):
    """Mỗi tiếng 0,2 giây, đủ để xếp mốc."""
    tu = chu.split()
    am = [(i * .2 + .1 * j, i * .2 + .1 * j + .1, k) for i, _ in enumerate(tu) for j, k in enumerate('ma')]
    return dict(x=np.zeros(int(len(tu) * .2 * 48000), np.float32), dai=len(tu) * .2, am_vi=am, tu=[[i * .2, i * .2 + .18, w] for i, w in enumerate(tu)], khop_tieng=True)


giong.doc = giong_gia
DS = kich_ban.doc_kich_ban()


class KichBan(unittest.TestCase):
    def test_du_50_va_khong_trung(self):
        self.assertEqual([t['ma'] for t in DS], [f'{i:03d}' for i in range(1, 51)])
        for k in ('ten', 'twist', 'kieu'):
            self.assertEqual(len({t[k] for t in DS}), 50, k)
        self.assertEqual(set(Counter(t['bo'] for t in DS).values()), {5})
        thu_tu = [tuple(b['mo'] + b['a'] for b in t['nhip']) for t in DS]
        self.assertEqual(len(set(thu_tu)), 50, 'hai tập có cùng chuỗi thử thách')
        cau = Counter(b[k].lower() for t in DS for b in t['nhip'] for k in ('loi1', 'loi2') if len(b[k].split()) > 4)
        self.assertEqual([c for c, n in cau.items() if n > 1], [])

    def test_so_no_noi_tiep(self):
        for a, b in zip(DS, DS[1:]):
            self.assertEqual(a['no_sau'], b['no_truoc'], b['ma'])

    def test_khong_co_chu_so_trong_loi(self):
        for t in DS:
            for b in t['nhip']:
                self.assertFalse(any(c.isdigit() for c in b['loi1'] + b['loi2']), t['ma'])


class MocThoiGian(unittest.TestCase):
    def test_moi_mo_dun_khong_tran(self):
        bt = {'nhay': '2345', 'thanh': ['', 'bi'], 'cua': ['sai', 'dung', 'dung:teo'], 'xu': ['', 'gia'], 'hop': list(man.MON), 'ket': ['buon', 'vui', 'cuoi', 'chi', 'mung']}
        for mo in man.MO_DUN:
            for a in bt.get(mo, ['']):
                for loi in ('', 'hôm nay em trả hết nợ nha'):
                    n = [dict(mo='bd', a='', cam1='', loi1='', cam2='', loi2='')] + [dict(mo=mo, a=a, cam1='dac_y', loi1=loi, cam2='', loi2=loi)] * 2
                    m, k, _ = kich_ban._xep(dict(ma='x', chu_de='keo', bo='09', nhip=n), '', None, 1, .5)
                    self.assertGreater(k, 60)
                    self.assertTrue(all(0 <= e['t'] <= k / 30 for e in m.sk), mo)

    def test_loi_khong_chong(self):
        for t in DS[:12]:
            _, n, c = kich_ban.xep(t, '')
            self.assertTrue(45 <= n / 30 <= 60, t['ma'])
            self.assertTrue(all(a['t'] + a['dai'] <= b['t'] for a, b in zip(c, c[1:])))


class PhanUng(unittest.TestCase):
    def test_du_20_bieu_cam_khac_nhau(self):
        v = [tuple(b[k] for k in phan_ung.MAT + phan_ung.NGUOI) for b in phan_ung.BIEU_CAM.values()]
        self.assertGreaterEqual(len(v), 20)
        self.assertEqual(len(set(v)), len(v))
        self.assertGreater(len({(b['vao'], b['giu'], b['ra']) for b in phan_ung.BIEU_CAM.values()}), 8)

    def test_tre_uu_tien_nguoi(self):
        sk = [dict(t=1, loai='chay'), dict(t=3, loai='suyt'), dict(t=3.2, loai='suyt'), dict(t=3.3, loai='nhat'), dict(t=6, loai='thang')]
        ds, nk = phan_ung.chon_phan_ung(sk, [], 1)
        t = {u['goc']: u for u in ds}
        self.assertTrue(.1 < t['suyt']['t'] - 3 < .3)
        self.assertNotIn('nhat', t)                     # đang hoảng thì không cười vì xu
        self.assertTrue(any(x.get('bo') == 'đang nguội' for x in nk))

    def test_hat_giong(self):
        sk = [dict(t=i, loai=k) for i, k in enumerate(('ne', 'suyt', 'nhat', 'thua', 'thang'))]
        a, b, c = (phan_ung.dien(sk, [], [], 240, s)[0] for s in (1, 1, 2))
        self.assertTrue(np.array_equal(a, b))
        self.assertGreater(np.abs(a - c).max(), .05)

    def test_mieng_khep_khi_m_b_p(self):
        F = phan_ung.dien([], [], [(1, 1.2, 'a', 1), (1.2, 1.4, 'm', 1), (1.4, 1.6, 'a', 1)], 90, 1)[0]
        self.assertGreater(F[32, 6], .5)
        self.assertLess(F[37, 6], .2)

    def test_tay_cham_phim(self):
        n = 90
        F, K, _, _ = phan_ung.dien([], [], [], n, 1)
        d = canh_ban.dung(Path(TAM.name) / 'b.gpv', n, '05', F, K, [(1, 'W', .2)], np.zeros(n), 64, 64, ne=(np.arange(n) // 30 == 1) * .65)
        for s in (1, -1):
            self.assertLess(np.linalg.norm(d['tay'][s]['ban'] - d['tay'][s]['nghi'], axis=1).max(), .03)
        self.assertGreater(d['nhan']['W'][32], .9)


class MayDung(unittest.TestCase):
    def test_dung_mot_khung_moi_chu_de(self):
        may = day_chuyen.may_dung()
        for i, t in enumerate({t['chu_de']: t for t in DS}.values()):
            m, n, c = kich_ban.xep(t, '')
            sk = phan_ung.dien(m.sk, [], [], n, 1, mau(nhan_vat.BO_DO[t['bo']]['kinh']))
            f = Path(TAM.name) / 'g.gpv'
            phu = canh_game.dung(m, n, t['bo'], sk, f, 216, 246, 1)
            o = subprocess.run([str(may), str(f), str(n // 2), '1'], capture_output=True, check=True).stdout
            a = np.frombuffer(o, np.uint8).reshape(246, 216, 3)
            self.assertGreater(a.std(), 20, t['chu_de'])
            self.assertLessEqual(len(qa.ngoai_khung(phu)), 2, t['ma'])
            b = subprocess.run([str(may), str(f), str(n // 2), '1'], capture_output=True, check=True).stdout
            self.assertEqual(o, b)                      # dựng lại khúc hỏng phải ra đúng hình cũ

    def test_cong_va_den_khong_chan_may_quay(self):
        """Cổng sập xong, đèn xanh rồi thì máy quay sau lưng của nhịp kế phải thấy MC, không kẹt sau vật."""
        for mo in ('quai', 'den'):
            n = [dict(mo=x, a=a, cam1='dac_y', loi1='một hai ba bốn', cam2='', loi2='một hai ba bốn năm') for x, a in (('bd', ''), (mo, ''), ('nhay', '3'), (mo, ''), ('bong', ''))]
            t = dict(ma='x', chu_de='keo', bo='09', nhip=n)
            m, k, _ = kich_ban._xep(t, '', None, 1, .5)
            f = Path(TAM.name) / 'c.gpv'
            canh_game.dung(m, k, '09', phan_ung.dien(m.sk, [], [], k, 1, mau(nhan_vat.BO_DO['09']['kinh'])), f, 54, 62, 1)
            x = np.flatnonzero(np.diff(np.r_[0, qa.bi_chan(f), 0]))
            self.assertLessEqual(max((x[1::2] - x[::2]).tolist() or [0]), 4, mo)

    def test_khong_canvas_khong_trinh_duyet(self):
        for f in list(Path(__file__).parent.glob('loi/*.py')) + list(Path(__file__).parent.glob('may/*.cpp')):
            s = f.read_text('utf-8').lower()
            for tu in ('import playwright', 'puppeteer', 'huggingface_hub', "getcontext('2d')"):
                self.assertNotIn(tu, s, f.name)


class DoQA(unittest.TestCase):
    def test_tuong_quan_do_dung_do_tre(self):
        x = np.random.default_rng(1).normal(size=300)
        r, d = qa.tuong_quan(np.roll(x, 3), x)
        self.assertEqual(d, 3)
        self.assertGreater(r, .95)

    def test_do_mieng_tren_hinh_that(self):
        """Há miệng thì số đo lên, khép thì xuống, kể cả bộ 01 áo đỏ, tai nghe đỏ."""
        n, d = 24, Path(TAM.name) / 'mieng'
        d.mkdir()
        F, K, _, _ = phan_ung.dien([], [], [(.4, .8, 'a', 1)], n, 1)
        canh_ban.dung(d / 'rong.gpv', n, '01', F, K, [], np.zeros(n), 1080, 688, 'rong', nhin_cam=np.ones(n))
        o = subprocess.run([str(day_chuyen.may_dung()), str(d / 'rong.gpv'), '0', str(n)], capture_output=True, check=True).stdout
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x688', '-r', '30', '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(d / 'a.mp4')], input=o, check=True)
        x = qa._mieng_hinh(d / 'a.mp4', 'khoi')
        self.assertGreater(np.corrcoef(x, F[:, 6])[0, 1], .8)

    def test_sai_lech(self):
        self.assertEqual(giong.sai_lech('Bi rớt rồi!', 'bi rớt rồi'), 0)
        self.assertGreater(giong.sai_lech('Bi rớt rồi!', 'con mèo'), .5)


if __name__ == '__main__':
    unittest.main(verbosity=1)
