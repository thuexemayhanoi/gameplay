#!/usr/bin/env python3
"""character-motion: one picture + one Vietnamese sentence -> cutout and motion clip, on the CPU."""
import argparse, json, os, platform, resource, subprocess, sys, time
from pathlib import Path
import cv2, numpy as np
from common import ROOT, Fail, read_rgba, config
VERSION = '1.0.0'
def say(*a): print('·', *a, file=sys.stderr, flush=True)
def prem(f, size):
    a = read_rgba(f); W, H = size; h, w = a.shape[:2]
    if (w, h) != size:      # cover the frame, keep proportions
        k = max(W/w, H/h); a = cv2.resize(a, (round(w*k), round(h*k)), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC); y, x = (a.shape[0]-H)//2, (a.shape[1]-W)//2; a = a[y:y+H, x:x+W]
    a = a.astype(np.float32)/255; a[..., :3] *= a[..., 3:]; return a
def pipe(args): return subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo']+args, stdin=subprocess.PIPE)
def find_rig(image, rig):
    if rig: return Path(rig)
    f = Path(image).with_suffix('').with_suffix('.rig.json'); return f if f.exists() else None
def out_size(W, H): return (1280, 720) if W >= H else (720, 1280)
def frame_fit(rig, W, H):
    """Region of the picture shown in the clip."""
    return rig.get('frame') or [0, 0, W, H]
def build_script(a, rig, out):
    from understand import understand
    from speech import read_wav, mouth_keys, tts
    import re
    if a.motion: m = json.loads(Path(a.motion).read_text(encoding='utf-8')); m['seconds'] = a.seconds; f = a.audio or m.get('speech', {}).get('file'); return m, Path(f) if f and Path(f).exists() else None
    quoted = re.findall(r'[“"«]([^”"»]{2,})[”"»]', a.prompt); audio = Path(a.audio) if a.audio else None; lines = []
    if quoted and not audio and a.voice: audio = tts(quoted[0], out/'voice.wav', a.voice_id, a.voice_speed); say('đã tạo giọng đọc tại máy')
    if audio:
        if not audio.exists(): raise Fail(f'Không thấy file giọng {audio}')
        x, sr = read_wav(audio); lines = [(x, sr)]
    txt = a.prompt+(' và nói chuyện' if audio and not quoted and 'nói' not in a.prompt.lower() else ''); sc = understand(txt, a.seconds, rig.get('view', 'bust'), rig, a.direction_ref, [len(x)/sr+.12 for x, sr in lines]); mouth = None
    if quoted and not audio: sc['warnings'].append('Có lời thoại nhưng không có file giọng: môi cử động theo chữ, clip im lặng, chưa kiểm tra khẩu hình')
    sp = [b for b in sc['beats'] if b['action'] == 'speak']
    if sp and lines: x, sr = lines[0]; mouth = [mouth_keys(x, sr, a.transcript or (quoted[0] if quoted else ''), sp[0]['start'])]; sc['speech'] = dict(file=str(audio), start=sp[0]['start'], seconds=round(len(x)/sr, 3), words=[[float(p), float(q), w] for p, q, w, _ in mouth[0]['words']])
    from performance import perform
    sc['score'] = perform(sc, a.fps, mouth, a.seed, rig.get('base')); sc['contacts'] = {h: dict(surface=q['surface'], anchor=q['pivot']) for h, q in rig.get('hands', {}).items()}; return sc, audio
def render_rig(a, rgba, rig, script, audio, out):
    from puppet import Puppet
    from performance import sample
    W, H = rgba.shape[1], rgba.shape[0]; x0, y0, w, h = frame_fit(rig, W, H); size = out_size(w, h); fps = a.fps; P = Puppet(rgba, rig, fps); C = sample(script['score'], script['seconds'], fps); N = len(C)
    sc = rig.get('scene', {}); base = Path(a.rig_file).parent; bgf = a.background or (base/sc['background'] if sc.get('background') else None); fgf = base/sc['foreground'] if sc.get('foreground') and not a.no_desk else None
    def scene(f):
        if f is None: return None
        q = prem(f, (w, h)); full = np.zeros((H, W, 4), np.float32); full[y0:y0+h, x0:x0+w] = q[:max(0, H-y0), :max(0, W-x0)]; return full
    bg = scene(bgf)
    if bg is None: g = np.linspace(.93, .74, H, dtype=np.float32)[:, None, None]; bg = np.dstack([np.ones((H, W, 3), np.float32)*g*np.float32([1., .93, .88]), np.ones((H, W, 1), np.float32)])
    fg = scene(fgf); s = f'{size[0]}x{size[1]}'; raw = ['-s', s, '-r', str(fps), '-i', '-']
    mp4 = out/'demo.mp4'; v = pipe(['-pix_fmt', 'bgr24']+raw+['-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-movflags', '+faststart', str(out/'.video.mp4')])
    al = pipe(['-pix_fmt', 'bgra']+raw+['-an', '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', '-vendor', 'apl0', '-qscale:v', '9', str(out/'demo-alpha.mov')]) if a.alpha else None
    if a.frames: (out/'frames').mkdir(exist_ok=True)
    shrink = lambda q: cv2.resize(q[y0:y0+h, x0:x0+w], size, interpolation=cv2.INTER_AREA)
    t0 = time.time()
    for i, c in enumerate(C):
        P.solve(c); o = shrink(P.compose(bg, fg)); v.stdin.write((o[..., :3]*255+.5).clip(0, 255).astype(np.uint8).tobytes())
        if a.alpha or a.frames:
            q = shrink(P.compose()); k = np.maximum(q[..., 3:], 1e-4); q = np.dstack([(q[..., :3]/k).clip(0, 1)*(q[..., 3:] > .003), q[..., 3:]]); q = (q*255+.5).clip(0, 255).astype(np.uint8)
            if al: al.stdin.write(q.tobytes())
            if a.frames: cv2.imwrite(str(out/'frames'/f'{i:04d}.png'), q)
        if i % 60 == 59: say(f'{i+1}/{N} khung, {(time.time()-t0)/(i+1):.2f} giây mỗi khung')
    for p in (v, al):
        if p: p.stdin.close(); 
        if p and p.wait(): raise Fail('FFmpeg báo lỗi khi ghi video')
    mix(out, script, audio, mp4, a); (out/'trace.json').write_text(json.dumps(dict(fps=fps, unit=P.scale, hip=P.J['hip'].tolist(), frames=P.trace, channels=C if a.keep_channels else None), ensure_ascii=False)); return dict(frames=N, size=list(size), ms_per_frame=round(1000*(time.time()-t0)/N), layers=P.report)
def mix(out, script, audio, mp4, a):
    v = out/'.video.mp4'; T = script['seconds']
    if not audio: v.replace(mp4); return
    st = script.get('speech', {}).get('start', 0.); inp = ['-i', str(v), '-i', str(audio)]; fl = f'[1:a]aresample=48000,adelay={round(st*1000)}:all=1[v0]'; n = '[v0]'; k = 1
    for f, t, g in [(x.split('@')[0], float(x.split('@')[1]), x.split('@')[2] if x.count('@') > 1 else '1') for x in a.sound or []]: k += 1; inp += ['-i', f]; fl += f';[{k}:a]aresample=48000,volume={g},adelay={round(t*1000)}:all=1[v{k}]'; n += f'[v{k}]'
    fl += f';{n}amix=inputs={k}:normalize=0,apad,atrim=0:{T},loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]'
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y']+inp+['-filter_complex', fl, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(mp4)], stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if r.returncode: raise Fail(r.stderr[-400:])
    v.unlink()
def main():
    p = argparse.ArgumentParser(description='Ảnh nhân vật + câu mô tả -> nhân vật tách nền và clip chuyển động'); p.add_argument('image'); p.add_argument('prompt', nargs='?', default='')
    p.add_argument('--preset', help='tên kịch bản mẫu trong presets/presets.json'); p.add_argument('--seconds', type=float, default=None); p.add_argument('--fps', type=int, default=30); p.add_argument('--mode', default='auto', choices=['auto', 'cutout', 'rig', 'transfer', 'generate']); p.add_argument('--driver', help='video diễn mẫu hoặc driver-motion.json đã lưu'); p.add_argument('--driver-start', type=float, default=0., help='giây bắt đầu lấy trong video mẫu'); p.add_argument('--audio', help='file lời thoại'); p.add_argument('--transcript', help='lời trong file giọng, để khớp môi theo chữ')
    p.add_argument('--background'); p.add_argument('--out', default='character-motion-out'); p.add_argument('--rig', dest='rig_file'); p.add_argument('--motion', help='dựng lại từ motion.json có sẵn'); p.add_argument('--region'); p.add_argument('--edit', help='JSON vùng giữ/xóa khi tách nền'); p.add_argument('--mask', help='mask.png đã sửa tay'); p.add_argument('--direction-ref', default='viewer', choices=['viewer', 'character'], help='trái/phải theo người xem (mặc định) hay theo nhân vật')
    p.add_argument('--voice', action='store_true', help='tự đọc lời trong ngoặc kép bằng giọng tại máy'); p.add_argument('--voice-id', type=int, default=3); p.add_argument('--voice-speed', type=float, default=.95); p.add_argument('--sound', action='append', help='tiếng thêm: file@giây@âm lượng'); p.add_argument('--no-alpha', dest='alpha', action='store_false'); p.add_argument('--frames', action='store_true', help='xuất chuỗi PNG trong suốt'); p.add_argument('--no-desk', action='store_true'); p.add_argument('--seed', type=int, default=7); p.add_argument('--keep-channels', action='store_true')
    a = p.parse_args(); pr = json.loads((ROOT/'presets'/'presets.json').read_text(encoding='utf-8'))
    if a.preset and a.preset not in pr: p.error('preset có: '+', '.join(pr))
    if a.preset: a.prompt = a.prompt or pr[a.preset]['prompt']; a.seconds = a.seconds or pr[a.preset]['seconds']
    if a.seconds is None: a.seconds = json.loads(Path(a.motion).read_text(encoding='utf-8'))['seconds'] if a.motion else 10.
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); t0 = time.time(); run = dict(version=VERSION, image=a.image, prompt=a.prompt, mode_asked=a.mode)
    def finish(status, code, **k):
        r = resource.getrusage(resource.RUSAGE_SELF); c = resource.getrusage(resource.RUSAGE_CHILDREN); run.update(status=status, seconds=round(time.time()-t0, 1), peak_ram_mb=round(r.ru_maxrss/1024), encoder_ram_mb=round(c.ru_maxrss/1024), machine=dict(cpu=os.cpu_count(), python=platform.python_version(), system=platform.platform()), **k); (out/'run.json').write_text(json.dumps(run, ensure_ascii=False, indent=1)); print(json.dumps({q: run[q] for q in run if q not in ('layers', 'machine')}, ensure_ascii=False)); sys.exit(code)
    try:
        if a.mode == 'generate':
            from generate import probe
            g = probe(); finish('UNAVAILABLE' if not g['available'] else 'OK', 5, generate=g, method='generate')
        from cutout import cutout
        rg = [int(v) for v in a.region.split(',')] if a.region else None; rf = find_rig(a.image, a.rig_file); a.rig_file = rf; rig = json.loads(rf.read_text(encoding='utf-8')) if rf else None
        say('tách nền'); edit = a.edit or (rf.parent/rig['mask_edit'] if rig and rig.get('mask_edit') else None); run['cutout'] = cutout(a.image, out/'cutout', region=rg, edit=edit, mask=a.mask, keep_alpha=not a.edit)
        if a.mode == 'cutout': finish('OK', 0, method='cutout')
        if not rig: finish('NEEDS_RIG', 4, method='cutout', note='Ảnh này chưa có file khớp xương (.rig.json) nên mới chỉ tách nền. Xem references/rig.md')
        if rig.get('style') == 'photo': finish('CUTOUT_ONLY', 4, method='cutout', note='Ảnh người trông như thật: công cụ này chỉ tách nền và thay nền')
        im = read_rgba(out/'cutout'/'cutout.png' if rig.get('source') == 'cutout' else a.image)
        if [im.shape[1], im.shape[0]] != rig['size']: raise Fail(f'Ảnh {im.shape[1]}x{im.shape[0]} không khớp rig {rig["size"]}')
        method = 'transfer' if a.driver and a.mode in ('auto', 'transfer') else 'rig'
        if a.mode == 'transfer' and not a.driver: finish('UNAVAILABLE', 5, method='transfer', note='Chế độ transfer cần video diễn mẫu: --driver video.mp4')
        run['reason'] = {'transfer': 'có video diễn mẫu nên lấy động tác từ video', 'rig': 'không có video diễn mẫu, không có mô hình sinh video tại máy; ảnh có rig nên dựng bằng xương'}[method]
        if method == 'transfer':
            from transfer import driver_score
            script, audio = driver_score(a, rig, out)
        else:
            if not a.prompt and not a.motion: raise Fail('Cần câu mô tả hành động')
            script, audio = build_script(a, rig, out)
        script['image'] = str(a.image); script['rig'] = str(rf); (out/'motion.json').write_text(json.dumps(script, ensure_ascii=False, indent=1)); run['warnings'] = script.get('warnings', [])
        for w in run['warnings']: say('LƯU Ý:', w)
        say(f'dựng bằng {method}'); run.update(render_rig(a, im, rig, script, audio, out)); finish('OK', 0, method=method)
    except Fail as e: say('LỖI:', e); finish('ERROR', 2, error=str(e))
if __name__ == '__main__': main()
