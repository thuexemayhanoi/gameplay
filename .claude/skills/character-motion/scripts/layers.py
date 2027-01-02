"""Split one flat picture into body-part layers and paint in what each part hides."""
import json
from pathlib import Path
import cv2, numpy as np
from common import Fail
def raster_poly(polys, shape, outset=0.):
    """Anti-aliased union of outlines, grown or shrunk by `outset` pixels. Works on the bounding box at 4x."""
    K = 4; out = np.zeros(shape, np.float32); A = np.vstack([np.float32(p) for p in polys]); m = int(abs(outset))+3
    x0, y0 = np.maximum(0, np.floor(A.min(0)).astype(int)-m); x1, y1 = np.minimum([shape[1], shape[0]], np.ceil(A.max(0)).astype(int)+m)
    if x1 <= x0 or y1 <= y0: return out
    a = np.zeros(((y1-y0)*K, (x1-x0)*K), np.uint8)
    for p in polys: cv2.fillPoly(a, [np.round(((np.float32(p)-[x0, y0])*K)*16).astype(np.int32)], 255, cv2.LINE_8, 4)
    if outset:
        r = abs(outset)*K; n = int(np.ceil(r)); yy, xx = np.mgrid[-n:n+1, -n:n+1]; k = ((xx**2+yy**2) <= r*r+.3).astype(np.uint8); a = cv2.dilate(a, k) if outset > 0 else cv2.erode(a, k)
    out[y0:y1, x0:x1] = cv2.resize(a, (x1-x0, y1-y0), interpolation=cv2.INTER_AREA).astype(np.float32)/255; return out
def raster_strokes(strokes, shape):
    S = 3; a = np.zeros((shape[0]*S, shape[1]*S), np.uint8)
    for s in strokes:
        w = max(1, round(s['width']*S))
        if 'ellipse' in s:
            cx, cy, rx, ry = [v*S for v in s['ellipse']]; cv2.ellipse(a, (round(cx), round(cy)), (round(rx), round(ry)), s.get('angle', 0), 0, 360, 255, w, cv2.LINE_AA)
        else: cv2.polylines(a, [np.round(np.float32(s['path'])*S).astype(np.int32)], False, 255, w, cv2.LINE_AA)
    return cv2.resize(a, shape[::-1], interpolation=cv2.INTER_AREA).astype(np.float32)/255
def push_pull(img, w):
    """Smooth fill of the unknown pixels (w=0) from the known ones, coarse to fine."""
    if min(w.shape) <= 2 or w.min() > 0: 
        m = (img*w[..., None]).sum((0, 1))/max(1e-6, w.sum()); return np.where(w[..., None] > 0, img, m)
    h2, w2 = (w.shape[0]+1)//2, (w.shape[1]+1)//2
    num = cv2.resize(img*w[..., None], (w2, h2), interpolation=cv2.INTER_AREA); den = cv2.resize(w, (w2, h2), interpolation=cv2.INTER_AREA)
    lo = push_pull(num/np.maximum(den, 1e-6)[..., None], (den > .02).astype(np.float32)); up = cv2.resize(lo, w.shape[::-1], interpolation=cv2.INTER_LINEAR)
    return img*w[..., None]+up*(1-w[..., None])
def fill(img, known, want):
    ys, xs = np.nonzero(want | known); y0, y1, x0, x1 = max(0, ys.min()-4), ys.max()+5, max(0, xs.min()-4), xs.max()+5
    sub = img[y0:y1, x0:x1].astype(np.float32); k = known[y0:y1, x0:x1].astype(np.float32); f = push_pull(sub, k)
    hole = k == 0; f2 = f
    for _ in range(3): f2 = np.where(hole[..., None], cv2.GaussianBlur(f2, (0, 0), 3), f)
    out = img.astype(np.float32).copy(); w = (want & ~known)[y0:y1, x0:x1]; out[y0:y1, x0:x1][w] = f2[w]; return out
def er(m, r): return cv2.erode(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))) > 0
def di(m, r): return cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))) > 0
def shape_of(p, sh, grow=0.):
    if 'strokes' in p: return raster_strokes(p['strokes'], sh)
    o = p.get('outset', 1.0)+grow; a = raster_poly(p['polygons'], sh, o)
    return np.maximum(a, raster_poly(p['thin'], sh, grow-.2)) if p.get('thin') else a      # thin: unlined strands, kept slightly inside
def split(rgba, rig):
    """Returns {part id: premultiplied float RGBA over the full picture} in back-to-front order."""
    sh = rgba.shape[:2]; img = rgba[:, :, :3].astype(np.float32); parts = rig['parts']; alpha = rgba[:, :, 3].astype(np.float32)/255 if rig.get('source') == 'cutout' else None; S = [shape_of(p, sh)*(1 if alpha is None else alpha) for p in parts]; out = {}; report = {}
    over = np.zeros(sh, np.float32)
    for i in range(len(parts)-1, -1, -1):
        p, a = parts[i], S[i]
        if p.get('ghost'): over = np.maximum(over, a); continue      # covers others, is not itself moved
        solid = a > .5; hidden = over > .02; line = p.get('line', 4)
        erase = np.zeros(sh, bool)
        for q in p.get('erase', []): erase |= (raster_strokes(q['strokes'], sh) if isinstance(q, dict) else raster_poly([q], sh)) > .02
        block = di(hidden, p.get('guard', 3)) | erase
        if p.get('only'):      # keep one material, e.g. dark hair strands over a bright sky
            dist = np.linalg.norm(img-np.float32(p['only']['color'])[::-1], axis=-1); k = np.clip(1-(dist-p['only']['tol'])/p['only'].get('soft', 40), 0, 1); k = np.where(di(hidden, 3), 1, k); a = a*k; solid = a > .5; block = block | ((dist > p['only']['tol']) & ~hidden)
        rim = solid & ~er(solid, line)
        src = solid & ~block & ~rim; tex = img
        if src.sum() < 30: src = solid & ~block
        if src.sum() < 10: raise Fail(f'Bộ phận {p["id"]} bị che hết, không có màu để dựng')
        if p.get('clone'):     # repeat a visible piece of a regular pattern, e.g. keyboard keys
            tex = img.copy(); need = solid & block
            for dx, dy in p['clone']:
                M = np.float32([[1, 0, -dx], [0, 1, -dy]]); sh2 = cv2.warpAffine(img, M, sh[::-1], borderMode=cv2.BORDER_REPLICATE); ok = cv2.warpAffine((solid & ~block).astype(np.uint8), M, sh[::-1]) > 0
                take = need & ok; tex[take] = sh2[take]; need &= ~take
            if need.any(): tex = fill(tex, solid & ~need, solid)
        else:
            want = solid & block; tex = fill(img, src, di(solid, 3))*1.; keep = solid & ~block; tex[keep] = img[keep]
            n, lab, st, _ = cv2.connectedComponentsWithStats((want & ~erase).astype(np.uint8))      # small enclosed gaps: carry lines across
            for c in range(1, n):
                m = lab == c
                if st[c, 4] < 4000 and not (di(m, 2) & ~solid).any():
                    x, y, w, h = st[c, :4]; q = (slice(max(0, y-14), y+h+14), slice(max(0, x-14), x+w+14)); g = cv2.inpaint(img[q].astype(np.uint8), di(m, 1)[q].astype(np.uint8), 5, cv2.INPAINT_TELEA); z = di(m, 1)[q]; tex[q][z] = g[z]
            if p.get('stroke'):
                edge = np.clip(a-shape_of(p, sh, -p['stroke']['width']), 0, 1)*cv2.GaussianBlur((want & ~erase).astype(np.float32), (0, 0), 1.2)
                tex = tex*(1-edge[..., None])+np.float32(p['stroke']['color'])[::-1]*edge[..., None]
        for q in p.get('paint', []):      # small touch-ups in hidden spots, colour sampled from the picture itself
            col = img[int(q['from'][1]), int(q['from'][0])]; m = (raster_poly([q['polygon']], sh) if 'polygon' in q else raster_strokes([q], sh))*cv2.GaussianBlur(block.astype(np.float32), (0, 0), .8); tex = tex*(1-m[..., None])+col*m[..., None]
        # outermost pixels still hold some old background: take the colour from just inside
        core = er(solid, 1) if 'strokes' not in p else a > .93
        if core.any():
            lab = cv2.distanceTransformWithLabels((~core).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)[1]
            idx = np.zeros(lab.max()+1, np.int64); idx[lab[core]] = np.flatnonzero(core); near = tex.reshape(-1, 3)[idx[lab]]
            tex = np.where(((a > 0) & ~core)[..., None], near, tex)
        if alpha is not None: a = np.maximum(a, shape_of(p, sh)*cv2.GaussianBlur((over > .5).astype(np.float32), (0, 0), 1)*(alpha > .5))
        t = np.dstack([tex*a[..., None], a*255]).astype(np.float32)/255; out[p['id']] = t; report[p['id']] = dict(area=int(solid.sum()), hidden_pct=round(100*float((solid & hidden).sum())/max(1, solid.sum()), 1))
        over = np.maximum(over, a)
    return {p['id']: out[p['id']] for p in parts if p['id'] in out}, report
