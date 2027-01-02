#!/usr/bin/env python3
"""Measures a finished clip. Pictures are judged by eye and passed in with --scores; numbers here only back them up."""
import argparse, json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from common import read_rgba
def probe(f):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,codec_name,pix_fmt,width,height,r_frame_rate,nb_frames,duration', '-of', 'json', str(f)], capture_output=True, text=True); return json.loads(r.stdout)['streams']
def decode(f, w, h, pix='bgr24', ch=3, kind=np.uint8):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', str(f), '-f', 'rawvideo', '-pix_fmt', pix, '-'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL); n = w*h*ch*np.dtype(kind).itemsize
    while (q := p.stdout.read(n)) and len(q) == n: yield np.frombuffer(q, kind).reshape(h, w, ch)
    p.stdout.close(); e = p.stderr.read().decode(); p.wait()
    if e.strip(): raise RuntimeError('giải mã lỗi: '+e[:200])
def check(d, seconds, fps=30):
    d = Path(d); R = {}; ok = lambda n, v, **k: R.__setitem__(n, dict(result='PASS' if v else 'HOLD', **k)); S = probe(d/'demo.mp4'); v = next(s for s in S if s['codec_type'] == 'video'); w, h = v['width'], v['height']; N = round(seconds*fps)
    ok('định dạng', v['codec_name'] == 'h264' and v['pix_fmt'] == 'yuv420p' and v['r_frame_rate'] == f'{fps}/1' and int(v['nb_frames']) == N and (w, h) in ((1280, 720), (720, 1280)), codec=v['codec_name'], size=[w, h], frames=int(v['nb_frames']), fps=v['r_frame_rate'])
    a = next((s for s in S if s['codec_type'] == 'audio'), None); R['tiếng'] = dict(result='PASS' if a else 'CHƯA KIỂM TRA', note='có tiếng' if a else 'clip im lặng')
    cover = None; mov = d/'demo-alpha.mov'
    if mov.exists():
        m = probe(mov)[0]; lo, hi, soft, n, corner = 9e9, 0, 0, 0, 0; cover = np.zeros((h, w), bool)
        for q in decode(mov, w, h, 'rgba64le', 4, np.uint16): al = q[..., 3]; cover |= al > 200; lo, hi = min(lo, al.min()), max(hi, al.max()); soft += ((al > 3000) & (al < 62000)).mean(); corner = max(corner, al[:20, :20].max()); n += 1
        ok('kênh trong suốt', m['codec_name'] == 'prores' and 'a' in m['pix_fmt'] and n == N and lo == 0 and hi > 65000 and corner == 0, codec=m['codec_name'], pix_fmt=m['pix_fmt'], frames=n, alpha_min=int(lo), alpha_max=int(hi), soft_edge_pct=round(100*soft/n, 2))
    first = prev = None; dead = []; black = 0; drift = 0.; moved = []
    for i, f in enumerate(decode(d/'demo.mp4', w, h)):
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32); black += g.mean() < 8
        if first is None: first = g
        if cover is not None: out = ~cv2.dilate(cover.astype(np.uint8), np.ones((25, 25))).astype(bool); drift = max(drift, float(np.abs(g-first)[out].mean()))
        if prev is not None: c = float(np.abs(g-prev).mean()); moved.append(c); dead.append(c < .02)
        prev = g
    run = best = 0
    for x in dead: run = run+1 if x else 0; best = max(best, run)
    ok('giải mã đủ khung', i+1 == N and black == 0, decoded=i+1, black_frames=int(black)); ok('không đứng hình', best <= 3, longest_still_frames=best)
    if cover is not None: ok('nền và máy quay đứng yên', drift < 1.0, max_gray_change=round(drift, 3), measured_pct=round(100*float(out.mean()), 1), note='đo ở vùng nhân vật không bao giờ che')
    T = json.loads((d/'trace.json').read_text()); F = T['frames']; u = T['unit']; M = json.loads((d/'motion.json').read_text()); hd = np.array([f['head'] for f in F]); acc = np.abs(np.diff(hd, 2, axis=0)).max()/u
    ok('chuyển động mượt', acc < 32, max_head_acceleration_px=round(float(acc), 1), note='điểm ảnh ở khổ 1920, mỗi khung bình phương')
    if 'shoulder_l' in F[0]:
        g = lambda k: np.array([f[k] for f in F]); mid = (g('shoulder_l')+g('shoulder_r'))/2; rest = mid[0]; rel = (hd-hd[0])-(mid-rest)
        from performance import sample
        ch = sample(M['score'], M['seconds'], fps); lean = g('lean'); pk = int(np.abs(lean).argmax())
        ok('đầu, vai, tay chuyển động riêng', np.abs(rel).max() > 20 and np.abs(mid-rest).max() > 20, peak_second=round(pk/fps, 2), head_shift=np.round(hd[pk]-hd[0]).tolist(), shoulder_shift=np.round(mid[pk]-rest).tolist(), head_minus_shoulder=np.round(rel[pk]).tolist(), keyboard_hand_shift=np.round(g('tip_r')[pk]-g('tip_r')[0]).tolist(), hip_shift=[round(ch[pk]['root_x']), 0], note='mỗi phần dịch một khoảng khác nhau, tay trên bàn phím gần như đứng yên: không phải xê dịch cả tấm ảnh')
        C = [b for b in M.get('beats', []) if b['action'] == 'dodge']
        if C: a0, a1 = int(C[0]['start']*fps), int(C[0]['end']*fps); s = np.sign(hd[a0:a1, 0][np.abs(hd[a0:a1, 0]-hd[a0, 0]).argmax()]-hd[a0, 0]); ok('đúng hướng né', (s < 0) == (C[0]['direction'] == 'left'), asked=C[0]['direction'], head_dx=round(float(hd[a0:a1, 0][np.abs(hd[a0:a1, 0]-hd[a0, 0]).argmax()]-hd[a0, 0]), 1))
        st = max(g('stretch_l').max(), g('stretch_r').max()); ok('xương tay giữ độ dài', st < 1.06, max_stretch=round(float(st), 3), elbow_bend_deg=[round(float(min(g('bend_l').min(), g('bend_r').min())), 1), round(float(max(g('bend_l').max(), g('bend_r').max())), 1)])
        lift = np.array([c['hand_lift'] for c in ch]); down = lift < 1; slip = np.abs(g('tip_r')-g('tip_r')[0]).max(1); ok('tay bám bàn phím', slip[down].max() < 6, max_slip_px_when_down=round(float(slip[down].max()), 2), lifted_frames=int((~down).sum()), lands_again_second=round(float((np.nonzero(~down)[0].max()+1)/fps), 2) if (~down).any() else None)
    if 'speech' in M and a:
        sp = M['speech']; x = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(d/'demo.mp4'), '-vn', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True, stdin=subprocess.DEVNULL).stdout; x = np.frombuffer(x, np.float32); e = np.array([np.sqrt((x[int(i*16000/fps):int((i+1)*16000/fps)]**2).mean()+1e-12) for i in range(N)]); i0, i1 = max(4, int(sp['start']*fps)), min(N-4, int((sp['start']+sp['seconds'])*fps))
        from performance import sample
        o = np.array([c['open'] for c in sample(M['score'], M['seconds'], fps)]); k = np.ones(3)/3; es = np.convolve(e, k, 'same'); best = max(((np.corrcoef(o[i0:i1], es[i0+l:i1+l])[0, 1], l) for l in range(-4, 5)), key=lambda q: q[0]); ok('môi khớp tiếng', best[0] > .3 and abs(best[1]) <= 3, correlation=round(float(best[0]), 2), offset_frames=int(best[1]), note='độ mở miệng so với độ to của tiếng; nghe thật vẫn cần tai người')
    return R
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('dir'); p.add_argument('--seconds', type=float, default=10); p.add_argument('--fps', type=int, default=30); a = p.parse_args(); r = check(a.dir, a.seconds, a.fps); print(json.dumps(r, ensure_ascii=False, indent=1)); sys.exit(any(v['result'] == 'HOLD' for v in r.values()))
