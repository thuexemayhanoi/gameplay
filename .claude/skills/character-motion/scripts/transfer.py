#!/usr/bin/env python3
"""Performer video -> motion only (angles, offsets, expression weights). No frame, face shape or skin is kept."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np
from common import CACHE, config, Fail
SW = 390.      # shoulder width of the reference puppet, pixels at 1920 wide
def read_video(f, start, seconds):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,avg_frame_rate:format=duration', '-of', 'json', str(f)], capture_output=True, text=True)
    if r.returncode: raise Fail(f'Không đọc được video {f}')
    j = json.loads(r.stdout); s = j['streams'][0]; a, b = map(float, s['avg_frame_rate'].split('/')); fps = min(30., a/b); w, h = s['width'], s['height']; k = min(1., 960/max(w, h)); w, h = int(w*k)//2*2, int(h*k)//2*2
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(start), '-t', str(seconds), '-i', str(f), '-vf', f'fps={fps},scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    while (q := p.stdout.read(w*h*3)) and len(q) == w*h*3: yield np.frombuffer(q, np.uint8).reshape(h, w, 3), fps
    p.wait()
def capture(f, start=0., seconds=10.):
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    m = config('models'); path = lambda n: str(CACHE/'models'/m[n]['file']); V = vision.RunningMode.VIDEO
    F = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=path('face-landmarker')), running_mode=V, output_face_blendshapes=True, output_facial_transformation_matrixes=True, num_faces=1)); P = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=path('pose-landmarker')), running_mode=V)); rows = []; fps = 30.
    for i, (im, fps) in enumerate(read_video(f, start, seconds)):
        h, w = im.shape[:2]; I = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(im)); t = int(i*1000/fps); a = F.detect_for_video(I, t); b = P.detect_for_video(I, t); r = {}
        if a.face_landmarks:
            q = np.array([[p.x*w, p.y*h, p.z*w] for p in a.face_landmarks[0]]); ang = lambda y, x: np.degrees(np.arctan2(y, x)); L, R, T, C = q[234], q[454], q[10], q[152]; M = np.array(a.facial_transformation_matrixes[0])[:3, :3]; M = M/np.linalg.norm(M, axis=0); s = {c.category_name: c.score for c in a.face_blendshapes[0]}; g = lambda *n: float(np.mean([s.get(x, 0) for x in n]))
            r.update(roll=ang(q[263][1]-q[33][1], q[263][0]-q[33][0]), yaw=ang(M[0, 2], M[2, 2]), pitch=-np.degrees(np.arcsin(np.clip(M[1, 2], -1, 1))), fx=(L[0]+R[0])/2, fy=(L[1]+R[1])/2, blink_r=g('eyeBlinkLeft'), blink_l=g('eyeBlinkRight'), jaw=g('jawOpen'), smile=g('mouthSmileLeft', 'mouthSmileRight'), pucker=max(g('mouthPucker'), g('mouthFunnel')), squint=g('cheekSquintLeft', 'cheekSquintRight', 'eyeSquintLeft', 'eyeSquintRight'), up=max(g('browInnerUp'), g('browOuterUpLeft', 'browOuterUpRight')), down=g('browDownLeft', 'browDownRight'), wide=g('eyeWideLeft', 'eyeWideRight'), gx=g('eyeLookOutLeft', 'eyeLookInRight')-g('eyeLookInLeft', 'eyeLookOutRight'), gy=g('eyeLookDownLeft', 'eyeLookDownRight')-g('eyeLookUpLeft', 'eyeLookUpRight'))
        if b.pose_landmarks:
            p = b.pose_landmarks[0]; A, B = p[12], p[11]      # viewer-left and viewer-right shoulders
            if min(A.visibility, B.visibility) > .5:
                r.update(sx=(A.x+B.x)*w/2, sy=(A.y+B.y)*h/2, sw=np.hypot((B.x-A.x)*w, (B.y-A.y)*h), tilt=np.degrees(np.arctan2((B.y-A.y)*h, (B.x-A.x)*w)))
                for n, k in (('l', 16), ('r', 15)):
                    if p[k].visibility > .6 and 0 < p[k].y < 1: r.update({f'w{n}x': p[k].x*w, f'w{n}y': p[k].y*h})
        rows.append(r)
    F.close(); P.close()
    if not rows: raise Fail('Video không có khung hình nào trong đoạn đã chọn')
    return rows, fps
def clean(rows, key, fps, gap=.5):
    """Fill short occlusions, ease long ones back to neutral, then remove jitter without flattening the move."""
    from scipy.signal import medfilt, savgol_filter
    x = np.array([r.get(key, np.nan) for r in rows], float); ok = ~np.isnan(x)
    if ok.sum() < 3: return None, 0.
    med = np.median(x[ok]); i = np.arange(len(x)); y = np.interp(i, i[ok], x[ok]); near = np.abs(i[:, None]-i[ok][None]).min(1)/fps; y = med+(y-med)*np.clip(1-(near-gap)/gap, 0, 1)
    if len(y) >= 7: y = medfilt(y, 3); n = max(5, int(fps*.3)//2*2+1); y = savgol_filter(y, min(n, len(y)//2*2-1), 2) if len(y) > n else y
    return y, float(ok.mean())
def to_score(rows, fps):
    K = {k for r in rows for k in r}; D = {}; cov = {}
    for k in K: D[k], cov[k] = clean(rows, k, fps)
    if D.get('yaw') is None: raise Fail('Không thấy mặt người diễn trong video')
    N = len(rows); z = np.zeros(N); calm = np.argsort(np.abs(D['yaw'])+np.abs(D['roll'])+.5*np.abs(D['pitch']-np.median(D['pitch']))+(np.abs(D['tilt'])*2 if D.get('tilt') is not None else 0))[:max(3, N//8)]; d = lambda k: D[k]-np.median(D[k][calm]) if D.get(k) is not None else z
    have = D.get('sw') is not None; sw = np.median(D['sw'][calm]) if have else None; px = SW/sw if have else SW/250; L = np.clip(d('tilt')*1.15, -17, 17) if have else z; n1 = lambda k, a, b: np.clip((D[k]-a)/(b-a), 0, 1)
    sx = d('sx')*px if have else z; C = dict(lean=L, root_x=np.clip(sx, -60, 60), head_roll=np.clip(d('roll')-.55*L, -15, 15), head_yaw=np.clip(d('yaw')*.62, -26, 26), head_pitch=np.clip(d('pitch')*.6, -14, 14), head_x=np.clip((d('fx')-(d('sx') if have else 0))*px-np.sin(np.radians(L))*300, -46, 46), head_y=np.clip((d('fy')-(d('sy') if have else 0))*px*.5, -14, 30),
        blink_l=n1('blink_l', .25, .62), blink_r=n1('blink_r', .25, .62), open=np.clip(D['jaw']*1.5-.04, 0, 1), smile=np.clip(.35+D['smile']*.95-D['down']*.25, -.6, 1.2), eye_smile=np.clip(D['smile']*.9, 0, .8), blush=np.clip(D['smile']*.8, 0, .8), round=np.clip(D['pucker']*1.1-.25, 0, .8), brow=np.clip((D['up']-np.median(D['up']))*1.4-(D['down']-np.median(D['down']))*.9, -1, 1), wide=np.clip(D['wide']*1.6, 0, 1), gaze_x=np.clip(d('gx')*1.3, -1, 1), gaze_y=np.clip(d('gy')*1.2, -1, 1), twist=np.clip(d('yaw')*.14, -7, 7))
    if have: sh = np.clip(-d('sy')*px, -10, 34); C.update(shrug_l=sh, shrug_r=sh)
    if D.get('wlx') is not None and cov['wlx'] > .5: C.update(mouse_x=np.clip(d('wlx')*px, -44, 44), mouse_y=np.clip(d('wly')*px, -10, 10))
    if D.get('wrx') is not None and cov['wrx'] > .5: C.update(hand_x=np.clip(d('wrx')*px*.4, -18, 18), hand_lift=np.clip(-d('wry')*px, 0, 34))
    t = np.arange(N)/fps; keys = {k: [[round(float(a), 3), round(float(b), 4)] for a, b in zip(t, v)] for k, v in C.items()}; seen = dict(face=round(cov['yaw'], 3), shoulders=round(cov.get('sx', 0), 3), wrist_left=round(cov.get('wlx', 0), 3), wrist_right=round(cov.get('wrx', 0), 3))
    return dict(keys=keys, cycles=[dict(t0=0, t1=N/fps, hz=.29, hz2=.29, decay=0, phase=0, amp=dict(breath=.7))], taps={}, blinks=[], no_blink=[]), seen
def driver_score(a, rig, out):
    f = Path(a.driver); mark = dict(beats=[], unsupported=[], view=rig.get('view', 'bust'), text=a.prompt)
    if not f.exists(): raise Fail(f'Không thấy video diễn mẫu {f}')
    if f.suffix == '.json': m = json.loads(f.read_text(encoding='utf-8'))
    else:
        rows, fps = capture(f, a.driver_start, a.seconds); score, seen = to_score(rows, fps); m = dict(kind='driver-motion', source=f.name, sha256=hashlib.sha256(f.read_bytes()).hexdigest(), start=a.driver_start, fps=fps, seconds=round(len(rows)/fps, 3), seen=seen, score=score); (out/'driver-motion.json').write_text(json.dumps(m, ensure_ascii=False))
    w = [f'Lấy động tác từ video: thấy mặt {m["seen"]["face"]:.0%}, vai {m["seen"]["shoulders"]:.0%} số khung']
    if max(m['seen']['wrist_left'], m['seen']['wrist_right']) < .5: w.append('Video không thấy bàn tay: tay nhân vật giữ nguyên trên chuột và bàn phím, ngón tay chưa lấy được')
    return dict(mark, version=1, method='transfer', seconds=min(a.seconds, m['seconds']), driver={k: m[k] for k in ('source', 'sha256', 'start', 'seconds', 'seen')}, score=m['score'], warnings=w), (Path(a.audio) if a.audio else None)
if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('video'); p.add_argument('out'); p.add_argument('--start', type=float, default=0); p.add_argument('--seconds', type=float, default=10); a = p.parse_args(); rows, fps = capture(a.video, a.start, a.seconds); s, seen = to_score(rows, fps); Path(a.out).write_text(json.dumps(dict(kind='driver-motion', source=Path(a.video).name, sha256='', start=a.start, fps=fps, seconds=len(rows)/fps, seen=seen, score=s))); print(seen)
