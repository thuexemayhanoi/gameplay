"""Run: <venv>/bin/python -m unittest discover -s tests   (from the skill folder)"""
import json, sys, tempfile, unittest
from pathlib import Path
import cv2, numpy as np
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT/'scripts'))
from common import Fail, read_rgba
from understand import understand
from performance import perform, sample
from puppet import Puppet, CH
from speech import syllable, align, mouth_keys
S = ROOT/'samples'; RIG = json.loads((S/'mc-cherry.rig.json').read_text(encoding='utf-8')); IMG = read_rgba(S/'mc-cherry.png')
acts = lambda t, **k: [b['action'] for b in understand(t, **k)['beats']]
def play(text, seconds, rig=RIG, img=IMG):
    sc = understand(text, seconds, rig.get('view', 'bust')); sc['score'] = perform(sc, 30, base=rig.get('base')); P = Puppet(img, rig, 30); C = sample(sc['score'], seconds, 30)
    for c in C: P.solve(c)
    return sc, P, C
class Language(unittest.TestCase):
    def test_order(self): self.assertEqual(acts('Cô gái đang chơi game, bất ngờ nghiêng sang trái né xe, nhìn camera bật cười rồi tiếp tục bấm phím'), ['play', 'dodge', 'look_camera', 'laugh', 'play'])
    def test_direction(self):
        for w, d in (('trái', 'left'), ('phải', 'right')): self.assertEqual(understand(f'nghiêng sang {w} né xe')['beats'][0]['direction'], d)
        self.assertEqual(understand('né sang trái', direction_ref='character')['beats'][0]['direction'], 'right')
    def test_time_marks(self): b = understand('0–2 giây chơi game. 2–4 giây né phải. 4–6 giây cười', 6)['beats']; self.assertEqual([(x['start'], x['end']) for x in b], [(0, 2), (2, 4), (4, 6)])
    def test_says_what_it_cannot_do(self): r = understand('đứng dậy vẫy tay rồi mỉm cười'); self.assertEqual(len(r['unsupported']), 2); self.assertEqual([b['action'] for b in r['beats']], ['smile'])
    def test_rejects_nonsense(self): self.assertRaises(Fail, understand, 'con mèo leo cây')
    def test_negation(self): self.assertEqual(acts('không cười, chỉ gật đầu'), ['nod'])
    def test_different_text_different_motion(self): a, b = (perform(understand(t, 3), 30) for t in ('né trái', 'lắc đầu')); self.assertNotEqual(a['keys'], b['keys'])
class Motion(unittest.TestCase):
    def test_dodge_sides(self):
        for w, s in (('trái', -1), ('phải', 1)):
            _, P, _ = play(f'chơi game rồi nghiêng sang {w} né xe rồi chơi game', 5); x = np.array([f['head'][0] for f in P.trace]); self.assertGreater(s*(x[np.abs(x-x[0]).argmax()]-x[0]), 90)
    def test_hands_stay_on_keyboard_and_bones_keep_length(self):
        for w in ('trái', 'phải'):
            _, P, C = play(f'chơi game rồi né {w} rồi chơi game', 5); tip = np.array([f['tip_r'] for f in P.trace]); down = np.array([c['hand_lift'] < 1 for c in C]); self.assertLess(np.abs(tip[down]-tip[0]).max(), 6); self.assertLess(max(f['stretch_l'] for f in P.trace), 1.01)
    def test_repeatable(self): a, b = play('né trái', 2), play('né trái', 2); self.assertEqual(a[1].trace, b[1].trace)
    def test_rest_pose_matches_picture(self):
        P = Puppet(IMG, RIG, 30); o = P.render(dict(CH)); a = o[..., 3] > .99; box = np.zeros(a.shape, bool); box[150:850, 800:1200] = True; self.assertLess(np.abs(o[..., :3]*255-IMG[..., :3])[a & box].mean(), 4)
    def test_alpha_is_clean(self): o = Puppet(IMG, RIG, 30).render(dict(CH)); self.assertEqual(o[:30, :30, 3].max(), 0); self.assertTrue((o[..., :3].max(-1) <= o[..., 3]+.02).all())
    def test_second_character(self):
        rig = json.loads((S/'avatar.rig.json').read_text(encoding='utf-8')); sc, P, _ = play('nghiêng sang trái né xe rồi cười lớn', 3, rig, read_rgba(S/'avatar.png')); x = np.array([f['head'][0] for f in P.trace]); self.assertLess((x-x[0]).min(), -25); self.assertIsNotNone(P.compose())
class Voice(unittest.TestCase):
    def test_syllables(self): self.assertEqual(syllable('ngoài?')[0], 'K'); self.assertEqual(syllable('mình')[0], 'M'); self.assertEqual(syllable('làm')[2], 'M'); self.assertEqual(syllable('gì')[1], ['i'])
    def test_alignment_follows_sound(self):
        sr = 16000; t = np.arange(int(sr*.2))/sr; tone = np.sin(2*np.pi*200*t)*np.hanning(len(t)); a = np.concatenate([np.zeros(sr//10)]+[np.concatenate([tone, np.zeros(sr//20)]) for _ in range(4)]).astype(np.float32); T = align(a, sr, ['ba', 'ba', 'ba', 'ba'])
        for i, (x, y) in enumerate(T): self.assertAlmostEqual((x+y)/2, .2+i*.25, delta=.07)
    def test_lips_close_on_m(self): a = np.random.default_rng(0).normal(0, .2, 16000).astype(np.float32); k = mouth_keys(a, 16000, 'ma ma', 0)['keys']; self.assertEqual(max(v for _, v in k['press_lips']), 1)
class Cutout(unittest.TestCase):
    def test_keeps_good_alpha(self):
        from cutout import cutout
        with tempfile.TemporaryDirectory() as d: r = cutout(S/'avatar.png', d); self.assertIn('giữ nguyên', r['method']); self.assertEqual(read_rgba(Path(d)/'cutout.png').shape, read_rgba(S/'avatar.png').shape)
    def test_hand_made_mask(self):
        from cutout import cutout
        with tempfile.TemporaryDirectory() as d:
            im = np.full((200, 240, 3), (200, 120, 60), np.uint8); cv2.circle(im, (120, 100), 60, (40, 40, 220), -1); m = np.zeros((200, 240), np.uint8); cv2.circle(m, (120, 100), 60, 255, -1); cv2.imwrite(f'{d}/a.png', im); cv2.imwrite(f'{d}/m.png', m); cutout(f'{d}/a.png', f'{d}/o', mask=f'{d}/m.png'); a = read_rgba(f'{d}/o/cutout.png')[..., 3]; self.assertGreater(a[100, 120], 250); self.assertLess(a[5, 5], 5)
class Checker(unittest.TestCase):
    def test_speech_up_to_the_last_frame(self):
        import subprocess, wave
        from qa import check
        with tempfile.TemporaryDirectory() as d:
            sr = 16000; t = np.arange(int(sr*.9))/sr; w = wave.open(f'{d}/v.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((8000*np.sin(2*np.pi*220*t)*np.abs(np.sin(9*t))).astype(np.int16).tobytes()); w.close()
            subprocess.run([sys.executable, str(Path(__file__).parents[1]/'scripts'/'animate.py'), str(S/'mc-cherry.png'), 'nhìn camera nói "ba ba ba"', '--audio', f'{d}/v.wav', '--seconds', '1', '--no-alpha', '--out', f'{d}/o'], check=True, capture_output=True); self.assertIn('môi khớp tiếng', check(f'{d}/o', 1))
class Generate(unittest.TestCase):
    def test_never_pretends(self):
        from generate import probe
        self.assertEqual(probe()['status'], 'UNAVAILABLE')
if __name__ == '__main__': unittest.main()
