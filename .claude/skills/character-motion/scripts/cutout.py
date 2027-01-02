#!/usr/bin/env python3
"""Cut a character out of its background on the CPU. Keeps good alpha, otherwise segments, then refines hair edges."""
import argparse, json, sys, time
from pathlib import Path
import cv2, numpy as np
from common import CACHE, config, save_rgba, read_rgba, checker, Fail

def onnx_mask(name, bgr):
    import onnxruntime as ort
    spec = config('models')[name]; f = CACHE/'models'/spec['file']
    if not f.exists(): raise Fail(f'Chưa có model {spec["file"]}. Chạy: bash install.sh')
    o = ort.SessionOptions(); o.enable_cpu_mem_arena = False; o.enable_mem_pattern = False; o.log_severity_level = 3
    s = ort.InferenceSession(str(f), o, providers=['CPUExecutionProvider'])
    h, w = bgr.shape[:2]; n = spec['size']; k = n/max(h, w) if spec.get('letterbox') else None
    rgb = bgr[:, :, ::-1]
    if k:
        nh, nw = round(h*k), round(w*k); x = np.zeros((n, n, 3), np.float32); oy, ox = (n-nh)//2, (n-nw)//2
        x[oy:oy+nh, ox:ox+nw] = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA)/255.
    else: x = cv2.resize(rgb, (n, n), interpolation=cv2.INTER_AREA).astype(np.float32)/255
    x = (x-np.float32(spec['mean']))/np.float32(spec['std'])
    y = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0].squeeze()
    if k: y = y[oy:oy+nh, ox:ox+nw]
    y = (y-y.min())/max(1e-6, y.max()-y.min())
    return cv2.resize(y, (w, h), interpolation=cv2.INTER_CUBIC).clip(0, 1)

def selfie_classes(bgr):
    """MediaPipe: 0 background, 1 hair, 2 body skin, 3 face skin, 4 clothes, 5 others. Runs on overlapping tiles for detail."""
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    f = CACHE/'models'/config('models')['selfie-multiclass']['file']
    seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
        base_options=BaseOptions(model_asset_path=str(f)), output_confidence_masks=True, output_category_mask=False))
    h, w = bgr.shape[:2]; acc = np.zeros((h, w, 6), np.float32); wt = np.zeros((h, w, 1), np.float32)
    def run(x, y, s, weight):
        t = bgr[y:y+s, x:x+s]; r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(t[:, :, ::-1])))
        m = np.stack([np.asarray(c.numpy_view()).squeeze() for c in r.confidence_masks], -1)
        if m.shape[:2] != t.shape[:2]: m = cv2.resize(m, t.shape[1::-1])
        yy, xx = np.mgrid[0:t.shape[0], 0:t.shape[1]]
        f = weight*np.minimum(np.minimum(xx, t.shape[1]-1-xx)/t.shape[1], np.minimum(yy, t.shape[0]-1-yy)/t.shape[0])[..., None]+1e-3
        acc[y:y+s, x:x+s] += m*f; wt[y:y+s, x:x+s] += f
    run(0, 0, max(h, w), 1.)
    s = min(h, w)
    if s > 300:
        for y in {0, h-s}:
            for x in np.unique(np.linspace(0, w-s, max(1, int(np.ceil(w/s*1.5)))).astype(int)): run(int(x), y, s, 2.)
    seg.close(); return acc/wt

def apply_edits(m, edits, shape):
    """Edits are saved as polygons: keep / remove / refine (let matting decide)."""
    unk = np.zeros(shape, bool)
    for e in edits:
        if e['do'] == 'only':      # outline drawn by hand: nothing outside it survives
            from layers import raster_poly
            m = m*raster_poly([np.float32(q) for q in e['polygons']], shape, e.get('grow', 1.5)); continue
        p = np.round(np.float32(e['polygon'])*8).astype(np.int32); a = np.zeros(shape, np.uint8); cv2.fillPoly(a, [p], 255, cv2.LINE_AA, 3)
        a = a.astype(np.float32)/255
        if 'color' in e: continue      # colour keys run after matting
        if e['do'] == 'keep': m = np.maximum(m, a)
        elif e['do'] == 'remove': m = m*(1-a)
        elif e['do'] == 'refine': unk |= a > .5
        else: raise Fail(f'Không hiểu thao tác mask: {e["do"]}')
    return m, unk

def grabcut(bgr, m):
    g = np.full(m.shape, cv2.GC_PR_BGD, np.uint8); g[m > .5] = cv2.GC_PR_FGD
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)); g[cv2.erode(m, k) > .9] = cv2.GC_FGD; g[cv2.dilate(m, k) < .1] = cv2.GC_BGD
    a, b = np.zeros((1, 65)), np.zeros((1, 65)); cv2.grabCut(bgr, g, None, a, b, 4, cv2.GC_INIT_WITH_MASK)
    return ((g == 1) | (g == 3)).astype(np.float32)

def matte(bgr, m, band, hair=None, unk=None):
    """Closed-form matting in a narrow band (wider on hair), then true foreground colours so the old background does not bleed."""
    from pymatting import estimate_alpha_cf, estimate_foreground_ml
    K = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))
    hard = (m > .5).astype(np.uint8); fg = cv2.erode(hard, K(band)); bg = 1-cv2.dilate(hard, K(band))
    if hair is not None:
        r = band*3; near = cv2.dilate((hair > .5).astype(np.uint8), K(r)); edge = cv2.dilate(hard, K(r))-cv2.erode(hard, K(r))
        w = (near & edge) > 0; fg[w & (cv2.erode(hard, K(band*2)) == 0)] = 0; bg[w & (cv2.dilate(hard, K(r)) == 1)] = 0
    if unk is not None: fg[unk] = 0; bg[unk] = 0
    tri = np.full(m.shape, .5); tri[fg > 0] = 1; tri[bg > 0] = 0
    ys, xs = np.nonzero(tri > 0); y0, y1, x0, x1 = max(0, ys.min()-20), ys.max()+20, max(0, xs.min()-20), xs.max()+20
    img = bgr[y0:y1, x0:x1, ::-1].astype(np.float64)/255; t = tri[y0:y1, x0:x1]
    a = np.zeros(m.shape); al = estimate_alpha_cf(img, t, laplacian_kwargs=dict(epsilon=1e-6), cg_kwargs=dict(maxiter=600, rtol=1e-5)); a[y0:y1, x0:x1] = al
    a = np.clip((a-.04)/.92, 0, 1); F = bgr[:, :, ::-1].astype(np.float32)/255
    F[y0:y1, x0:x1] = estimate_foreground_ml(img, a[y0:y1, x0:x1]); return a.astype(np.float32), F[:, :, ::-1]

def edges_sheet(bgr_f, a, out, zooms):
    h, w = a.shape; A = a[..., None]; ck = checker(h, w)
    V = [bgr_f*A*255, bgr_f*A*255+255*(1-A), bgr_f*A*255+ck*(1-A)]
    ys, xs = np.nonzero(a > .05); x0, x1, y0, y1 = max(0, xs.min()-12), min(w, xs.max()+12), max(0, ys.min()-12), min(h, ys.max()+12)
    W = 1440; top = np.hstack([cv2.resize(v[y0:y1, x0:x1], (W//3, round((y1-y0)*W/3/(x1-x0))), interpolation=cv2.INTER_AREA) for v in V]); rows = [top]
    for z in zooms:
        x, y, s, t = z; s = min(s, w-x); t = min(t, h-y)
        rows.append(np.hstack([cv2.resize(v[y:y+t, x:x+s], (W//3, round(t*W/3/s)), interpolation=cv2.INTER_CUBIC) for v in V]))
    cv2.imwrite(str(out), np.vstack(rows).clip(0, 255).astype(np.uint8))

def cutout(image, out, model='auto', region=None, edit=None, mask=None, zooms=None, band=None, keep_alpha=True):
    t0 = time.time(); out = Path(out); out.mkdir(parents=True, exist_ok=True); im = read_rgba(image); H, W = im.shape[:2]; rep = dict(image=str(image), size=[W, H])
    ed = json.loads(Path(edit).read_text()) if edit else {}
    region = region or ed.get('region'); zooms = zooms or ed.get('zooms'); model = ed.get('model', model) if model == 'auto' else model
    alpha0 = im[:, :, 3].astype(np.float32)/255
    if mask is None and (alpha0 < .02).mean() > .03 and (alpha0 > .98).mean() > .01 and keep_alpha:
        a, F = alpha0, im[:, :, :3].astype(np.float32)/255; rep['method'] = 'alpha có sẵn, giữ nguyên'
    else:
        x, y, w, h = region or (0, 0, W, H); bgr = im[y:y+h, x:x+w, :3].copy(); hair = None; unk = None
        good = (im[:, :, 3] < 5).mean() > .03
        if good and not mask: m = im[y:y+h, x:x+w, 3].astype(np.float32)/255; model = 'alpha'; rep['method'] = 'alpha có sẵn + vùng sửa'
        elif mask:
            m = cv2.imread(str(mask), 0).astype(np.float32)/255
            if m.shape != (H, W): raise Fail('mask phải đúng kích thước ảnh gốc')
            m = m[y:y+h, x:x+w]; rep['method'] = 'mask sửa tay'
        else:
            cls = None
            if model == 'auto':
                cls = selfie_classes(bgr); skin = (cls[..., 3] > .6).mean(); hairy = (cls[..., 1] > .6).mean(); face = face_found(bgr)
                model = 'photo' if face and skin > .005 and hairy > .003 else 'anime'; rep['auto'] = dict(face=bool(face), skin=round(float(skin), 4))
            if model == 'photo':
                cls = selfie_classes(bgr) if cls is None else cls; p = onnx_mask('isnet-general-use', bgr); q = onnx_mask('u2net-human', bgr)
                m = np.minimum(np.maximum(p, q*.9), q); hair = cls[..., 1]; rep['method'] = 'ISNet + U2Net người + MediaPipe + matting'
            elif model == 'grabcut':
                m = np.zeros((h, w), np.float32); rep['method'] = 'vùng chọn + GrabCut + matting'
            else: m = onnx_mask({'anime': 'isnet-anime', 'general': 'isnet-general-use'}[model], bgr); rep['method'] = f'ISNet {model} + matting'
        es = [dict(e, polygon=(np.float32(e['polygon'])-[x, y]).tolist()) if 'polygon' in e else dict(e, polygons=[(np.float32(q)-[x, y]).tolist() for q in e['polygons']]) for e in ed.get('edits', [])]
        m, unk = apply_edits(m, es, m.shape); rep['edits'] = len(es)
        if model == 'grabcut': m = grabcut(bgr, m)
        n, lab, st, _ = cv2.connectedComponentsWithStats((m > .5).astype(np.uint8))
        if n < 2: raise Fail('Không tìm thấy nhân vật. Hãy chọn vùng bằng --region hoặc --edit')
        big = st[1:, 4].max(); keep = np.isin(lab, 1+np.nonzero(st[1:, 4] > big*ed.get('min_island', .01))[0]); m = m*cv2.dilate(keep.astype(np.uint8), np.ones((9, 9), np.uint8))
        b = band or ed.get('band') or (4 if model == 'photo' else 2); al, fc = matte(bgr, m, b, hair, unk)
        for e in es:      # old background seen through gaps: remove it by colour inside the marked area
            if 'color' in e:
                z = np.zeros((h, w), np.uint8); cv2.fillPoly(z, [np.round(np.float32(e['polygon'])).astype(np.int32)], 1); d = np.linalg.norm(bgr.astype(np.float32)-np.float32(e['color'])[::-1], axis=-1); k = np.clip((d-e['tol'])/e.get('soft', 45), 0, 1); al = np.where(z > 0, al*(k if e['do'] == 'remove' else 1-k), al).astype(np.float32)
        a = np.zeros((H, W), np.float32); a[y:y+h, x:x+w] = al; F = im[:, :, :3].astype(np.float32)/255; F[y:y+h, x:x+w] = fc
    save_rgba(out/'cutout.png', np.dstack([F*255, a*255])); cv2.imwrite(str(out/'mask.png'), (a*255).round().astype(np.uint8))
    ys, xs = np.nonzero(a > .05); bw = xs.max()-xs.min(); s = max(120, bw//4)
    zooms = zooms or [[int(max(0, (xs.min()+xs.max())//2-s)), int(ys.min()), int(2*s), int(s)]]
    edges_sheet(F, a, out/'edges.png', zooms)
    fill = (a[ys.min():ys.max()+1, xs.min():xs.max()+1] > .5).mean()
    rep.update(model=model, bbox=[int(xs.min()), int(ys.min()), int(bw+1), int(ys.max()-ys.min()+1)], box_fill=round(float(fill), 3), soft_pixels=int(((a > .05) & (a < .95)).sum()), seconds=round(time.time()-t0, 1))
    if fill > .97: raise Fail('Mask gần như hình chữ nhật, chưa phải tách nền')
    (out/'cutout.json').write_text(json.dumps(rep, ensure_ascii=False, indent=1)); return rep

def face_found(bgr):
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    f = CACHE/'models'/config('models')['face-landmarker']['file']
    d = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(f)), num_faces=1))
    r = d.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(bgr[:, :, ::-1]))); d.close(); return r.face_landmarks

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('image'); p.add_argument('--out', required=True); p.add_argument('--model', default='auto', choices=['auto', 'photo', 'anime', 'general', 'grabcut'])
    p.add_argument('--region', help='x,y,rộng,cao của khung chứa nhân vật'); p.add_argument('--edit', help='JSON các vùng keep/remove/refine'); p.add_argument('--mask', help='mask.png đã sửa tay'); p.add_argument('--band', type=int)
    a = p.parse_args()
    try: print(json.dumps(cutout(a.image, a.out, a.model, [int(v) for v in a.region.split(',')] if a.region else None, a.edit, a.mask, band=a.band, keep_alpha=not a.edit), ensure_ascii=False))
    except Fail as e: print('LỖI:', e, file=sys.stderr); sys.exit(2)
