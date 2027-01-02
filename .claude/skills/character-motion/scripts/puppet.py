"""The puppet: joints, depth, contacts, hair physics and the face. Input is a channel table, output is RGBA frames."""
import numpy as np, cv2
from raster import draw
from layers import split, shape_of, raster_poly, raster_strokes, fill, di, er
D = np.pi/180
CH = dict(lean=0, twist=0, slump=0, push=0, shrug_l=0, shrug_r=0, breath=0, head_yaw=0, head_pitch=0, head_roll=0, head_x=0, head_y=0,
  gaze_x=0, gaze_y=0, blink=0, blink_l=0, blink_r=0, wide=0, eye_smile=0, brow=0, brow_in=0, brow_tilt=0, open=0, wide_mouth=0, round=0, smile=.5, press_lips=0, tongue=0, teeth=1, blush=0,
  mouse_x=0, mouse_y=0, mouse_lift=0, click=0, hand_x=0, hand_y=0, hand_lift=0, k0=0, k1=0, k2=0, k3=0, k4=0,
  root_x=0, root_y=0, arm_l=0, arm_r=0, fore_l=0, fore_r=0, leg_l=0, leg_r=0, squash=0)
PX = {'slump', 'shrug_l', 'shrug_r', 'breath', 'head_x', 'head_y', 'mouse_x', 'mouse_y', 'mouse_lift', 'hand_x', 'hand_y', 'hand_lift', 'root_x', 'root_y'}      # channels in pixels of a 1920-wide picture
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def rot2(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s], [s, c]])
def ellipsoid(x, y, d):
    if 'flat' in d: return np.full(np.shape(x), float(d['flat']))
    (cx, cy), (rx, ry, rz) = d['center'], d['radius']; q = 1-((x-cx)/rx)**2-((y-cy)/ry)**2; z = rz*.5*(q+np.sqrt(q*q+.03))+d.get('offset', 0)
    for bx, by, sx, sy, h in d.get('bumps', []): z = z+h*np.exp(-((x-bx)/sx)**2-((y-by)/sy)**2)
    return z
def catmull(P, n=14):
    Q = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]]); out = []
    for i in range(1, len(Q)-2):
        t = np.linspace(0, 1, n, endpoint=i == len(Q)-3)[:, None]; a, b, c, d = Q[i-1:i+3]
        out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3))
    return np.vstack(out)
class Spring:
    """Semi-implicit spring towards a moving target. Gives overshoot and follow-through."""
    def __init__(s, x, hz, damp): s.x = np.array(x, float); s.v = np.zeros_like(s.x); s.w = 2*np.pi*hz; s.z = damp
    def step(s, target, dt, n=4):
        h = dt/n
        for _ in range(n): s.v += h*(s.w**2*(target-s.x)-2*s.z*s.w*s.v); s.x += h*s.v
        return s.x
class Layer:
    def __init__(s, p, tex, step):
        s.p, s.id, s.attach = p, p['id'], p['attach']; a = tex[..., 3]; ys, xs = np.nonzero(a > .004); pad = 3; H, W = a.shape
        x0, x1, y0, y1 = max(0, xs.min()-pad), min(W-1, xs.max()+pad), max(0, ys.min()-pad), min(H-1, ys.max()+pad)
        s.ox, s.oy = x0, y0; s.tex = np.ascontiguousarray(tex[y0:y1+1, x0:x1+1]).copy(); h, w = s.tex.shape[:2]
        gx = np.linspace(0, w-1.01, max(2, int(np.ceil(w/step))+1)); gy = np.linspace(0, h-1.01, max(2, int(np.ceil(h/step))+1))
        s.U, s.V = np.meshgrid(gx, gy); s.x, s.y = s.U+x0, s.V+y0; gh, gw = len(gy)-1, len(gx)-1; s.ok = np.zeros((gh, gw), bool)
        b = (s.tex[..., 3] > .004)
        for i in range(gh):
            for j in range(gw): s.ok[i, j] = b[int(gy[i]):int(gy[i+1])+2, int(gx[j]):int(gx[j+1])+2].any()
    def draw(s, out, X, Y, tex=None, mode=0, k=1.): draw(out, s.tex if tex is None else tex, X, Y, s.U, s.V, s.ok, mode, k)

class Face:
    """Eyes, brows and mouth are lifted off the picture and redrawn in the face texture, then turned with the head."""
    def __init__(s, rgba, rig, L):
        s.f = f = rig['face']; s.L = L; img = rgba[:, :, :3].astype(np.float32)/255; sh = img.shape[:2]; base = np.zeros(sh+(3,), np.float32); t = L.tex; base[L.oy:L.oy+t.shape[0], L.ox:L.ox+t.shape[1]] = t[..., :3]
        s.clean = t.copy(); glass = np.zeros(sh, bool)
        for p in rig['parts']:
            if 'strokes' in p: glass |= raster_strokes([dict(q, width=q['width']+2) for q in p['strokes']], sh) > .05
        seen_ = np.ones(sh, bool); hit = False      # only pixels where the face itself is visible
        for p in rig['parts']:
            if p['id'] == 'face': hit = True; continue
            if hit and 'strokes' not in p: seen_ &= ~di(shape_of(p, sh) > .02, 1)
        s.eyes = []; yy, xx = np.mgrid[0:sh[0], 0:sh[1]].astype(np.float32)
        for e in f.get('eyes', []):
            up, lo = np.float32(e['upper']), np.float32(e['lower']); up = up[np.argsort(up[:, 0])]; lo = lo[np.argsort(lo[:, 0])]
            xa, xb = up[0, 0], up[-1, 0]; w = xb-xa; x0, x1 = int(xa-w*.42), int(xb+w*.42); y0, y1 = int(up[:, 1].min()-w*.45), int(lo[:, 1].max()+w*.35)
            cols = np.arange(x0, x1, dtype=np.float32); U0 = np.interp(cols, up[:, 0], up[:, 1]); L0 = np.interp(cols, lo[:, 0], lo[:, 1])
            sl = (up[1, 1]-up[0, 1])/(up[1, 0]-up[0, 0]); sr = (up[-1, 1]-up[-2, 1])/(up[-1, 0]-up[-2, 0]); U0 = np.where(cols < xa, up[0, 1]+(cols-xa)*np.clip(sl, -.5, .5), np.where(cols > xb, up[-1, 1]+(cols-xb)*np.clip(sr, -.5, .5), U0))
            P = img[y0:y1, x0:x1]; B = base[y0:y1, x0:x1]; gx, gy = xx[y0:y1, x0:x1], yy[y0:y1, x0:x1]
            def matte(col):
                F = np.float32(col)[::-1]/255; d = F-B; return np.clip(((P-B)*d).sum(-1)/np.maximum(1e-4, (d*d).sum(-1)), 0, 1)
            a = matte(f['lash_color']); above = np.clip(U0[None]+np.where((cols > xa+2) & (cols < xb-2), 2.9, 30)[None]-gy, 0, 1)
            a = a*above*(~glass[y0:y1, x0:x1])*seen_[y0:y1, x0:x1]; a[a < .12] = 0; far = np.clip((U0[None]-gy)/(w*.03)-3.4, 0, 1)*((cols > xa-w*.02) & (cols < xb+w*.3)); mk = lambda q: np.dstack([np.broadcast_to(np.float32(f['lash_color'])[::-1]/255, P.shape)*q[..., None], q]).astype(np.float32); lash, extra = mk(a*(1-far)), mk(a*far)
            low = matte(f['skin_line'])*(np.abs(gy-L0[None]) < w*.09)*((cols > xa-2) & (cols < xb+2))*(gy > L0[None]-1); low[low < .15] = 0; lower = np.dstack([np.broadcast_to(np.float32(f['skin_line'])[::-1]/255, P.shape)*low[..., None], low])
            cx, cy, r = e['iris']; R = int(r+4); ix, iy = int(cx), int(cy); I = img[iy-R:iy+R+1, ix-R:ix+R+1].copy(); ry, rx = np.mgrid[-R:R+1, -R:R+1].astype(np.float32); ry -= cy-iy; rx -= cx-ix
            ux = np.interp(rx[0]+cx, cols, U0); seen = (ry+cy) > ux[None]+r*.28; mir = cv2.flip(I, 0)*.62; I = np.where(seen[..., None], I, mir); I = np.where(seen[..., None], I, cv2.GaussianBlur(I, (0, 0), 2)); ia = np.clip(r+1.2-np.hypot(rx, ry), 0, 1)
            s.eyes.append(dict(x0=x0, y0=y0, cols=cols, U0=U0, L0=L0, xa=xa, xb=xb, w=w, h=float((L0-U0)[(cols > xa) & (cols < xb)].max()), lash=lash, extra=extra, lower=lower.astype(np.float32), iris=np.dstack([I*ia[..., None], ia]).astype(np.float32), ic=(cx, cy), R=R, side=e['side'], gx=gx, gy=gy))
        s.brows = []
        for poly, c in zip(f.get('brows', []), f.get('brow_centers', [])):
            p = np.float32(poly); x0, y0 = (p.min(0)-26).astype(int); x1, y1 = (p.max(0)+26).astype(int); a = raster_poly([poly], sh, .8)[y0:y1, x0:x1]; F = img[y0:y1, x0:x1]; core = a > .9
            s.brows.append(dict(x0=x0, y0=y0, t=np.dstack([np.broadcast_to(np.median(F[core], 0), F.shape)*a[..., None], a]).astype(np.float32), c=c, w=float(p[:, 0].max()-p[:, 0].min())))
    def over(s, T, x0, y0, rgb_or_tex, a=None):
        """Composite a patch given in picture coordinates onto the (premultiplied) face texture."""
        t = rgb_or_tex if a is None else np.dstack([rgb_or_tex*a[..., None], a]); x0 -= s.L.ox; y0 -= s.L.oy; h, w = t.shape[:2]; a0, b0 = max(0, y0), max(0, x0); a1, b1 = min(T.shape[0], y0+h), min(T.shape[1], x0+w)
        t = t[a0-y0:a1-y0, b0-x0:b1-x0]; R = T[a0:a1, b0:b1]; k = R[..., 3:4]; R[..., :3] = R[..., :3]*(1-t[..., 3:4])+t[..., :3]*k
    def paint(s, c):
        T = s.clean.copy(); f = s.f
        for cx, cy in f.get('cheeks', []):
            if c['blush'] > .01:
                r = 34; yy, xx = np.mgrid[-r:r+1, -r-14:r+15]; a = np.exp(-(xx/24.)**2*1.2-(yy/14.)**2*1.2)*.55*c['blush']; s.over(T, int(cx)-r-14, int(cy)-r, np.broadcast_to(np.float32(f['blush'])[::-1]/255, a.shape+(3,)), a.astype(np.float32))
        for e in s.eyes: s.eye(T, e, c)
        for i, b in enumerate(s.brows):
            sd = -1 if i == 0 else 1; h, w = b['t'].shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); u = np.clip(sd*(xx+b['x0']-b['c'][0])/(b['w']/2), -1.4, 1.4)
            dy = -c['brow']*b['w']*.2-c['brow_in']*b['w']*.13*np.clip(-u, 0, 1.2)+c['brow_tilt']*b['w']*.12*u*-1
            s.over(T, b['x0'], b['y0'], cv2.remap(b['t'], xx, yy-dy.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT))
        if 'mouth' in f: s.mouth(T, c)
        return T
    def eye(s, T, e, c):
        cols, U0, L0, w = e['cols'], e['U0'], e['L0'], e['w']; t = np.clip((cols-e['xa'])/w*2-1, -1.25, 1.25); q = np.clip(1-t*t, 0, 1); cl = np.clip(max(c['blink'], c['blink_l' if e['side'] < 0 else 'blink_r']), 0, 1); sm = np.clip(c['eye_smile'], 0, 1); wd = np.clip(c['wide'], 0, 1)
        corner = np.interp(cols, [e['xa'], e['xb']], [L0[np.argmin(abs(cols-e['xa']))], L0[np.argmin(abs(cols-e['xb']))]])
        down = L0-1.5-.05*e['h']*q; happy = corner+e['h']*.14-e['h']*.50*q; C = down*(1-sm)+happy*sm; op = U0-wd*e['h']*.17*q
        U = op*(1-cl)+C*cl; ia, ib = np.searchsorted(cols, e['xa']), min(len(cols)-1, np.searchsorted(cols, e['xb'])); sh_ = U-U0; sh_[:ia] = sh_[ia]; sh_[ib:] = sh_[ib]; U = U0+sh_; L1 = L0+wd*1.5*q-sm*(1-cl)*e['h']*.16*q; Lo = L1*(1-cl*sm)+happy*(cl*sm); gx, gy = e['gx'], e['gy']
        m = np.clip(gy-U[None]+.5, 0, 1)*np.clip(Lo[None]-gy+.5, 0, 1)*np.clip(gx-e['xa']+.5, 0, 1)*np.clip(e['xb']-gx+.5, 0, 1)*np.clip((1-cl)*5, 0, 1)
        if m.max() > .02:
            ball = np.zeros(gx.shape+(3,), np.float32)+np.float32(s.f['sclera'])[::-1]/255; lim = w*.15; dx = np.clip(c['gaze_x'], -1, 1)*lim; dy = np.clip(c['gaze_y'], -1, 1)*lim*.62
            k = 1-.06*wd; I = cv2.remap(e['iris'], ((gx-e['ic'][0]-dx)/k+e['R']+(e['ic'][0]-int(e['ic'][0]))).astype(np.float32), ((gy-e['ic'][1]-dy)/k+e['R']+(e['ic'][1]-int(e['ic'][1]))).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            ball = ball*(1-I[..., 3:])+I[..., :3]; sh = .30*np.clip(1-(gy-U[None])/(e['h']*.3), 0, 1); ball = ball*(1-sh[..., None]*np.float32([.55, .65, .5])); s.over(T, e['x0'], e['y0'], ball, m.astype(np.float32))
        yy, xx = np.mgrid[0:gx.shape[0], 0:gx.shape[1]].astype(np.float32)
        s.over(T, e['x0'], e['y0'], cv2.remap(e['lower'], xx, yy-(Lo-L0)[None].astype(np.float32), cv2.INTER_LINEAR)*(1-cl*.9))
        s.over(T, e['x0'], e['y0'], cv2.remap(e['extra'], xx, yy-.45*(U-U0)[None].astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)*max(0., 1-2.4*cl*(1-sm*.7)))
        s.over(T, e['x0'], e['y0'], cv2.remap(e['lash'], xx, yy-(U-U0)[None].astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT))
    def mouth(s, T, c):
        m = s.f['mouth']; S = 4; (cx, cy), hw = m['center'], m['half']; lines = np.clip(c['open'], 0, 1.15); rd = np.clip(c['round'], 0, 1); sm = np.clip(c['smile'], -1, 1.2); wm = c['wide_mouth']; pr = np.clip(c['press_lips'], 0, 1); op = lines*(1-pr)
        half = hw*(1+.26*wm+.20*max(0, sm-.5)*1.6)*(1-.52*rd)*(1+.10*op*(1-rd)); H = hw*(1.50*op*(1-.18*rd)+.42*rd*min(1, op*3)); depth = m['depth']*(sm/.5)*(1-rd)*(1-.45*op); yc = cy-(sm-.5)*hw*.20-op*hw*.10
        t = np.linspace(-1, 1, 41); q = 1-t*t; U = yc+depth*q-rd*H*.42*np.sqrt(q)-op*hw*.05*q*max(0, .4-sm); Lw = yc+depth*q+H*((1-rd)*(1-np.abs(t)**2.9)**.62+rd*.62*np.sqrt(q)); X = cx+half*t
        x0, y0 = int(cx-hw*2), int(cy-hw*1.4); w, h = int(hw*4), int(hw*4.2); P = lambda x, y: np.round((np.stack([x-x0, y-y0], 1)*S)*16).astype(np.int32)
        A = np.zeros((h*S, w*S), np.uint8); cv2.fillPoly(A, [np.vstack([P(X, U), P(X, Lw)[::-1]])], 255, cv2.LINE_8, 4); col = np.zeros((h*S, w*S, 3), np.float32); al = np.zeros((h*S, w*S), np.float32); B = lambda v: np.float32(v)[::-1]/255
        inside = A > 0
        if H > .6:
            yy = np.mgrid[0:h*S, 0:w*S][0]/S+y0; g = np.clip((yy-yc)/(H+1), 0, 1)[..., None]; fillc = B(m['inside'])*(1-.25*g)+B([190, 74, 86])*.25*g
            tg = np.zeros_like(A); cv2.ellipse(tg, (int((cx-x0)*S), int((yc+depth+H*(1.06-.22*c['tongue'])-y0)*S)), (max(1, int(half*.66*S)), max(1, int(H*.42*S))), 0, 0, 360, 255, -1, cv2.LINE_AA); tg = cv2.GaussianBlur(tg, (0, 0), 2).astype(np.float32)[..., None]/255; fillc = fillc*(1-tg)+B(m['tongue'])*tg
            th = np.zeros_like(A); hh = min(H*.34, hw*.30)*c['teeth']*(1-.75*rd)
            if hh > .8: cv2.fillPoly(th, [np.vstack([P(X*1., U-1), P(X, U+hh*np.clip(q*3.2, 0, 1)**.6)[::-1]])], 255, cv2.LINE_8, 4)
            th = cv2.GaussianBlur(th, (0, 0), 1.2).astype(np.float32)[..., None]/255; fillc = fillc*(1-th)+B(m['teeth'])*th; col[inside] = fillc[inside]; al[inside] = 1
        ln = np.zeros_like(A); wd = max(1, round(m['width']*S*(1-.12*op))); cv2.polylines(ln, [P(X, U)], False, 255, wd, cv2.LINE_AA, 4)
        if H > .6: cv2.polylines(ln, [P(X, Lw)], False, 255, max(1, round(wd*.78)), cv2.LINE_AA, 4)
        for i in (0, -1): cv2.circle(ln, tuple(int(v/16) for v in P(X[[i]], U[[i]])[0]), int(wd*.52), 255, -1, cv2.LINE_AA)
        ln = ln.astype(np.float32)[..., None]/255; col = col*(1-ln)+B(m['line'])*ln; al = np.maximum(al, ln[..., 0])
        if 'lip' in m: lp = np.zeros_like(A); xs = np.linspace(-.5, .5, 15); yl = yc+depth+H+hw*.34+(1-4*xs*xs)*hw*.10; cv2.polylines(lp, [P(cx+xs*half, yl)], False, 255, max(1, int(wd*.7)), cv2.LINE_AA, 4); s.over(T, x0, y0, np.broadcast_to(B(m['lip']), (h, w, 3)), cv2.resize(cv2.GaussianBlur(lp, (0, 0), 3), (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)/255*.8)
        a = cv2.resize(al, (w, h), interpolation=cv2.INTER_AREA); co = cv2.resize(col*al[..., None], (w, h), interpolation=cv2.INTER_AREA); s.over(T, x0, y0, np.dstack([co, a]).astype(np.float32))

class Puppet:
    def __init__(s, rgba, rig, fps):
        s.rig, s.fps = rig, fps; s.H, s.W = rgba.shape[:2]; tex, s.report = split(rgba, rig); s.scale = rig.get('unit', 1.); s.layers = []
        for p in rig['parts']:
            if p.get('ghost'): continue
            s.layers.append(Layer(p, tex[p['id']], (6 if p['attach'].startswith('hand') else 11)*max(.45, s.scale)))
        s.by = {l.id: l for l in s.layers}; s.face = Face(rgba, rig, s.by['face']) if 'face' in rig and 'face' in s.by else None
        s.J = {k: np.array(v, float) for k, v in rig['joints'].items()}; s.reset(); s.full = rig.get('view') == 'full'; s.prep()
        s.shadow = {}
        for k in rig.get('hands', {}):
            a = s.by[k].tex[..., 3]; b = np.pad(a, 0); g = cv2.GaussianBlur(b, (0, 0), 6); s.shadow[k] = np.dstack([np.zeros(g.shape+(3,), np.float32), g]).astype(np.float32)
    def reset(s):
        s.sp = dict(lean=Spring(0., 2.5, .62), twist=Spring(0., 2.6, .7), yaw=Spring(0., 4.2, .82), pitch=Spring(0., 4., .72), roll=Spring(0., 3.2, .6), bow=Spring(0., 2.7, .28), slip=Spring([0., 0.], 5., .4), pend=Spring([0., 0.], 2.2, .22), reach=Spring(0., 3., .9)); s.lock = {}; s.ch = None; s.trace = []
    def prep(s):
        J, r = s.J, s.rig; s.arm = {}
        for sd in ('l', 'r'):
            if f'elbow_{sd}' not in J or f'arm_{sd}' not in s.by: continue
            S, E, W = (J[f'{n}_{sd}'] for n in ('shoulder', 'elbow', 'wrist')); L = s.by[f'arm_{sd}']; v = np.stack([L.x, L.y], -1); a, b = E[:2]-S[:2], W[:2]-E[:2]; ua, ub = a/np.linalg.norm(a), b/np.linalg.norm(b); bis = ua+ub; bis /= np.linalg.norm(bis)
            wf = ss(-62*s.scale, 62*s.scale, ((v-E[:2])*bis).sum(-1)); pu = ((v-S[:2])*ua).sum(-1); wc = 1-ss(-80*s.scale, 46*s.scale, pu)
            s.arm[sd] = dict(S=S, E=E, W=W, L1=np.linalg.norm(E-S), L2=np.linalg.norm(W-E), a=ua, b=ub, la=np.linalg.norm(a), lb=np.linalg.norm(b), wf=wf, wc=wc*(1-wf), v=v)
        if 'chain' in r:
            P = np.array(r['chain']['points'], float); s.cp = P; C = catmull(P); s.cl = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); L = s.by[next(l.id for l in s.layers if l.attach == 'chain')]; v = np.stack([L.x, L.y], -1).reshape(-1, 2)
            T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); i = np.argmin(((v[:, None]-C[None])**2).sum(-1), 1); d = v-C[i]; s.cidx = i; s.calong = (d*T[i]).sum(1); s.cside = (d*np.stack([-T[i][:, 1], T[i][:, 0]], 1)).sum(1)
        s.fw = {}
        for h, q in r.get('hands', {}).items():
            L = s.by[h]; v = np.stack([L.x, L.y], -1); D2 = []; Tt = []
            for f in q.get('fingers', []):
                b, t = np.array(f['base'], float), np.array(f['tip'], float); u = t-b; n = np.linalg.norm(u); k = ((v-b)*u).sum(-1)/n**2; near = np.linalg.norm(v-(b+np.clip(k, 0, 1.25)[..., None]*u), axis=-1); D2.append(near); Tt.append(np.clip(k, 0, 1.3))
            if D2: D2, Tt = np.array(D2), np.array(Tt); w = np.exp(-(D2/(8.5*s.scale))**2); w /= np.maximum(w.sum(0), 1e-3); w *= ss(26*s.scale, 15*s.scale, D2.min(0)); s.fw[h] = w*Tt**1.3
    # ---- frames of reference ----
    def body(s, x, y, z=0.):
        c, J = s.c, s.J; hip, ch = J['hip'], J['chest']; span = hip[1]-ch[1]; h = (hip[1]-y)/span; k = ss(0, 1, h); cx = hip[0]; tw = s.twist*D*k; X = (x-cx)*np.cos(tw)+z*np.sin(tw); Y = y-hip[1]
        zz = z*np.cos(tw)-(x-cx)*np.sin(tw); p = 1+(c['push']*.0011+(zz-z)*.00035)*k; X, Y = X*p, Y*p
        sd = x-cx; ws = ss(span*.12, span*.62, np.abs(sd))*ss(.35, 1.02, h); near = .30*ss(.8, 1.1, h); up = np.where(sd < 0, c['shrug_l'], c['shrug_r']); Y = Y-up*(ws+(1-ws)*near*.9)-c['breath']*(2.2*k+1.6*np.exp(-((h-.72)/.3)**2)); X = X+np.sign(sd)*c['breath']*1.1*ws
        a = s.lean*D*k; C, S = np.cos(a), np.sin(a); return cx+X*C-Y*S+c['root_x'], hip[1]+X*S+Y*C+c['slump']*k+c['root_y']
    def head(s, x, y, z):
        p, c = s.J['head'], s.c; X, Y = x-p[0], y-p[1]; f = 1500.; a, b, g = s.yaw*D, s.pitch*D, s.roll_total*D
        X, Z = X*np.cos(a)+z*np.sin(a), z*np.cos(a)-X*np.sin(a); Y, Z = Y*np.cos(b)+Z*np.sin(b), Z*np.cos(b)-Y*np.sin(b); k = (f-z)/(f-Z)*(1+c['push']*.0016); X, Y = X*k, Y*k
        return s.ho[0]+X*np.cos(g)-Y*np.sin(g), s.ho[1]+X*np.sin(g)+Y*np.cos(g)
    def solve(s, c):
        """Advance dynamics and joints by one frame."""
        dt = 1/s.fps; c = {k: v*s.scale if k in PX else v for k, v in c.items()}; s.c = c; lim = s.rig.get('limits', {}); cl = lambda v, k: float(np.clip(v, -lim.get(k, 99), lim.get(k, 99)))
        s.lean = float(s.sp['lean'].step(cl(c['lean'], 'lean'), dt)); s.twist = float(s.sp['twist'].step(c['twist'], dt)); s.yaw = float(s.sp['yaw'].step(cl(c['head_yaw'], 'head_yaw'), dt)); s.pitch = float(s.sp['pitch'].step(cl(c['head_pitch'], 'head_pitch'), dt)); rl = float(s.sp['roll'].step(cl(c['head_roll'], 'head_roll'), dt))
        s.roll_total = rl+s.lean*.55; p = s.J['head']; nx, ny = s.body(p[0], p[1], 0.); s.ho = np.array([nx+c['head_x'], ny+c['head_y']]); first = s.ch is None
        crown = np.array(s.head(p[0], p[1]-150*s.scale, 0.)); last = getattr(s, 'crown', crown) if not first else crown; vel = (crown-last)/dt; s.crown = crown; s.vel = vel
        s.bow = float(s.sp['bow'].step(np.clip(-vel[0]*.02/s.scale, -22, 22)+s.roll_total*.15, dt)); s.slip = s.sp['slip'].step(np.clip(-vel*.006, -5, 5)*s.scale, dt).copy()
        q = np.array(s.body(s.J['neck'][0], s.J['chest'][1], 0.)); lq = getattr(s, 'lq', q) if not first else q; s.lq = q; s.pend = s.sp['pend'].step(np.clip(-(q-lq)/dt*[.03, .01], -7, 7)*s.scale, dt).copy()
        for L in s.layers:
            k = L.p.get('lock')
            if k:
                a = np.array(s.head(p[0]+k['side']*120*s.scale, k['y0'], 0.)); sp = s.lock.setdefault(L.id, Spring(a, 2.3, .34))
                if first: sp.x = a.copy(); sp.v[:] = 0
                k['off'] = np.clip(sp.step(a, dt)-a, -46*s.scale, 46*s.scale)
        if 'chain' in s.rig: s.hair_chain(dt, first)
        A = s.arm.get('l')      # leaning onto the mouse arm: the mouse slides out to keep room for the forearm
        if A is not None and 'hand_l' in s.rig.get('hands', {}):
            S1 = np.array(s.body(A['S'][0], A['S'][1], 0.)); W1 = A['W'][:2]+[c['mouse_x'], 0]; d0 = np.linalg.norm(A['W'][:2]-A['S'][:2]); need = np.clip(.93*d0-np.linalg.norm(W1-S1), 0, 70*s.scale); c['mouse_x'] += float(s.sp['reach'].step(np.sign(A['W'][0]-A['S'][0])*need, dt))
            for _ in range(3):      # leaning away from it: the hand drags the mouse along, bones never grow
                q = s.ik('l', A, c); d = q['W']-q['S']; R = .996*(A['L1']+A['L2']); over = np.linalg.norm(d)-R
                if over > 0: c['mouse_x'] -= float(np.sign(d[0])*(abs(d[0])-np.sqrt(max(0., R*R-d[1]**2-d[2]**2))))
        s.armq = {}; tr = dict(head=[round(float(v), 2) for v in s.crown], lean=round(s.lean, 2), yaw=round(s.yaw, 2), pitch=round(s.pitch, 2), roll=round(s.roll_total, 2))
        for sd, A in s.arm.items(): s.armq[sd] = s.ik(sd, A, c); q = s.armq[sd]; tr.update({f'shoulder_{sd}': np.round(q['S'][:2], 2).tolist(), f'elbow_{sd}': np.round(q['E'][:2], 2).tolist(), f'wrist_{sd}': np.round(q['W'][:2], 2).tolist(), f'stretch_{sd}': round(q['stretch'], 4), f'bend_{sd}': round(q['bend'], 1), f'tip_{sd}': np.round(s.hand_xy(f'hand_{sd}', *s.rig['hands'][f'hand_{sd}']['pivot']), 2).tolist()})
        s.trace.append(tr)
    def hair_chain(s, dt, first):
        P = s.cp; z = s.rig['chain']['depth']; X, Y = s.head(P[:, 0], P[:, 1], np.full(len(P), float(z))); rigid = np.stack([X, Y], 1); n = len(P)
        if first: s.ch = rigid.copy(); s.cv = np.zeros_like(rigid)
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1); h = dt/6
        for _ in range(6):
            hang = rigid[0]+(P-P[0]); f = np.linspace(0, 1, n)[:, None]; target = rigid*(1-f*.75)+hang*f*.75; k = (2*np.pi*(3.4-2.35*f))**2; d = 2*(.34+.06*(1-f))*np.sqrt(k); s.cv += h*(k*(target-s.ch)-d*s.cv); new = s.ch+h*s.cv; new[:2] = rigid[:2]
            for _ in range(3):
                for i in range(1, n-1):
                    e = new[i+1]-new[i]; l = np.linalg.norm(e); new[i+1] -= e*(1-seg[i]/l)*.9
            s.cv = (new-s.ch)/h*.995; s.ch = new
    def hand_target(s, sd):
        c = s.c
        if sd == 'l': return np.array([c['mouse_x'], c['mouse_y']-c['mouse_lift']]), c['mouse_x']*.10-c['mouse_lift']*.12
        return np.array([c['hand_x'], c['hand_y']-c['hand_lift']]), c['hand_x']*.12+c['hand_lift']*.16
    def hand_xy(s, h, x, y):
        """Hands stay on their contact point. They only leave it when a lift or slide is asked for."""
        sd = h[-1]; off, a = s.hand_target(sd); pv = np.array(s.rig['hands'][h]['pivot'], float); R = rot2((a+s.drag.get(sd, 0))*D); X, Y = x-pv[0], y-pv[1]; return pv[0]+off[0]+R[0, 0]*X+R[0, 1]*Y, pv[1]+off[1]+R[1, 0]*X+R[1, 1]*Y
    drag = {}
    def ik(s, sd, A, c):
        S, E, W = A['S'], A['E'], A['W']; sx, sy = s.body(S[0], S[1], S[2]); S1 = np.array([sx, sy, S[2]+(s.twist*D)*(S[0]-s.J['hip'][0])*-1]); dx = S1[0]-S[0]; s.drag[sd] = float(np.clip(dx*.035, -7, 7)); wx, wy = s.hand_xy(f'hand_{sd}', W[0], W[1]); W1 = np.array([wx, wy, W[2]])
        d = W1-S1; n = np.linalg.norm(d); reach = A['L1']+A['L2']; st = max(1., n/(reach*.999)); L1, L2 = A['L1']*st, A['L2']*st; u = d/n; a = (L1**2-L2**2+n*n)/(2*n); h = np.sqrt(max(0, L1*L1-a*a)); r0 = W-S; u0 = r0/np.linalg.norm(r0); pole = (E-S)-((E-S)@u0)*u0; pole = pole-(pole@u)*u; pole /= np.linalg.norm(pole); E1 = S1+u*a+pole*h
        v1, v2 = E1-S1, W1-E1; bend = np.degrees(np.arccos(np.clip(v1@v2/np.linalg.norm(v1)/np.linalg.norm(v2), -1, 1))); return dict(S=S1, E=E1, W=W1, stretch=float(st), bend=float(bend))
    # ---- mesh deformation by part type ----
    def deform(s, L):
        x, y, p, c, at = L.x, L.y, L.p, s.c, L.attach
        if at == 'head':
            z = ellipsoid(x, y, p['depth']); xx, yy = x, y
            if p.get('turn'):     # show more of the near ear cup and less of the far one
                e = p['turn']; inner = s.J['head'][0]+e*118*s.scale; xx = inner+(x-inner)*(1-e*s.yaw*.016)
            if L.id == 'face' and 'jaw' in s.rig.get('face', {}): j = s.rig['face']['jaw']; yy = y+j['drop']*np.clip(c['open'], 0, 1.1)*ss(j['y0'], j['y1'], y)
            X, Y = s.head(xx, yy, z)
            if p.get('slip'): X, Y = X+s.slip[0], Y+s.slip[1]
            if 'swing' in p: q = s.head(np.float64(p['swing']['pivot'][0]), np.float64(p['swing']['pivot'][1]), z.flat[0]); R = rot2(s.bow*p['swing']['gain']*D); X, Y = q[0]+R[0, 0]*(X-q[0])+R[0, 1]*(Y-q[1]), q[1]+R[1, 0]*(X-q[0])+R[1, 1]*(Y-q[1])
            if 'lock' in p: k = p['lock']; w = np.clip((y-k['y0'])/(k['y1']-k['y0']), 0, 1)**1.5; X, Y = X+k['off'][0]*w, Y+k['off'][1]*w*.5
            return X, Y
        if at == 'chain':
            C = catmull(s.ch); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); i = s.cidx; q = C[i]+T[i]*s.calong[:, None]+np.stack([-T[i][:, 1], T[i][:, 0]], 1)*s.cside[:, None]; return q[:, 0].reshape(x.shape), q[:, 1].reshape(x.shape)
        if at == 'neck':
            X, Y = s.body(x, y, 20.); hx, hy = s.head(x, y, np.full(x.shape, 24.)); w = ss(s.J['neck'][1]+18*s.scale, s.J['head'][1]-4*s.scale, y); return X*(1-w)+hx*w, Y*(1-w)+hy*w
        if at == 'torso':
            X, Y = s.body(x, y, ellipsoid(x, y, s.rig['torso_depth']))
            if 'pendulum' in p: w = np.clip((y-p['pendulum']['pivot'][1])/30, 0, 1.4); X, Y = X+s.pend[0]*w*.6, Y
            return X, Y
        if at in ('arm_l', 'arm_r'):
            sd = at[-1]; A, q = s.arm[sd], s.armq[sd]; v = A['v']; out = 0
            for k, (P0, Q0, Q1, u, l, w) in enumerate(((A['S'], q['S'], q['E'], A['a'], A['la'], 1-A['wf']-A['wc']), (A['E'], q['E'], q['W'], A['b'], A['lb'], A['wf']))):
                d = v-P0[:2]; al = (d*u).sum(-1); ac = d[..., 0]*-u[1]+d[..., 1]*u[0]; e = Q1[:2]-Q0[:2]; n = np.linalg.norm(e); m = max(n, l*.8)
                e = e+u*max(0., .8*l-n)*1.6; e = e/np.linalg.norm(e)      # a bone pointing at the lens has no clear direction on screen: lean on the drawn one
                o = Q1[:2]-e*m if k else Q0[:2]; out = out+w[..., None]*(o+(al*m/l)[..., None]*e+ac[..., None]*np.array([-e[1], e[0]]))      # forearm hangs on the wrist, so the hand never comes off
            bx, by = s.body(x, y, ellipsoid(x, y, s.rig['torso_depth'])*.6); return out[..., 0]+A['wc']*bx, out[..., 1]+A['wc']*by
        if at in ('hand_l', 'hand_r'):
            X, Y = s.hand_xy(at, x, y)
            if L.id == at and at in s.fw:
                pr = [c[f'k{i}'] for i in range(5)] if at == 'hand_r' else [0, 0, c['click']*.25, c['click'], 0]; lift = c['hand_lift'] if at == 'hand_r' else c['mouse_lift']; n = len(s.fw[at])
                for i in range(n): a = pr[i] if i < len(pr) else 0; Y = Y+s.fw[at][i]*((5.5 if a > 0 else 11)*a*s.scale+min(8, lift*.25)*(1 if i else .3)); X = X+s.fw[at][i]*(-2.2*a)*(1 if at == 'hand_r' else 0)
            return X, Y
        if at == 'prop':
            X, Y = x.copy(), y.copy()
            for i, f in enumerate(s.rig['hands']['hand_r']['fingers']):
                a = max(0, c[f'k{i}'])*(c['hand_lift'] < 4)
                if a > .05: tx, ty = s.hand_xy('hand_r', *map(float, f['tip'])); Y = Y+3.4*a*np.exp(-((x-tx)/15)**2-((y-ty+2)/12)**2)
            return X, Y
        if at.startswith('bone:'): return s.bone(L, at[5:], x, y)
        raise ValueError(at)
    def bone(s, L, name, x, y):
        """Full-body parts: a bone turns about its joint and inherits its parent's motion."""
        b = s.rig['bones'][name]; J = s.J[b['joint']]; c = s.c; a = sum(c[k]*g for k, g in b.get('turn', {}).items())*D; w = ss(b.get('soft', [0, 1])[0], b.get('soft', [0, 1])[1], ((x-J[0])*b['dir'][0]+(y-J[1])*b['dir'][1])); R = rot2(a); X, Y = J[0]+R[0, 0]*(x-J[0])+R[0, 1]*(y-J[1]), J[1]+R[1, 0]*(x-J[0])+R[1, 1]*(y-J[1]); X, Y = x*(1-w)+X*w, y*(1-w)+Y*w
        if b.get('parent') == 'body': return s.body(X, Y, 0.)
        if b.get('parent') in s.rig['bones']: return s.bone(L, b['parent'], X, Y)
        return X+c['root_x'], Y+c['root_y']
    def compose(s, back=None, fore=None):
        """back/fore are premultiplied float pictures of the same size. Without them the result is the character alone."""
        out = np.zeros((s.H, s.W, 4), np.float32) if back is None else back.copy(); hands = s.rig.get('hands', {}); done = fore is None; ghosts = [p['id'] for p in s.rig['parts']]; gi = next((i for i, p in enumerate(s.rig['parts']) if p.get('ghost')), None)
        g = s.rig.get('ground')
        if g and back is not None: up = max(0., -s.c['root_y']); yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32); q = ((xx-g['center'][0]-s.c['root_x'])/(g['radius'][0]*(1+up*.004)))**2+((yy-g['center'][1])/g['radius'][1])**2; out[..., :3] *= (1-.42*np.exp(-q*1.4)/(1+up*.03))[..., None]
        for L in s.layers:
            if not done and gi is not None and ghosts.index(L.id) > gi: k = fore[..., 3:]; out *= 1-k; out += fore; done = True
            if L.id == 'mouse' and 'hand_l' in hands: s.cast(out, 'hand_l')
            if L.id == 'arm_l' and 'hand_r' in hands: s.cast(out, 'hand_r')
            X, Y = s.deform(L); L.draw(out, X, Y, s.face.paint(s.c) if (L.id == 'face' and s.face) else None)
        if not done: k = fore[..., 3:]; out = out*(1-k)+fore
        return out
    def render(s, c, back=None, fore=None): s.solve(c); return s.compose(back, fore)
    def cast(s, out, h):
        L = s.by[h]; X, Y = s.deform(L); up = s.c['mouse_lift'] if h == 'hand_l' else s.c['hand_lift']; L.draw(out, X+5+up*.25, Y+7+up*1.02, s.shadow[h], 1, .42/(1+up*.045))
