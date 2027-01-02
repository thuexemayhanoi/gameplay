"""Beats -> channel keys. This is the acting: anticipation, overshoot, eyes before head, settle."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from puppet import CH
GAME = dict(head_yaw=-19, head_pitch=8, head_roll=-1.5, gaze_x=-.5, gaze_y=.5, lean=-2, twist=-5, push=5, smile=.4)
CAM = dict(head_yaw=1, head_pitch=-1, head_roll=0, gaze_x=0, gaze_y=0, lean=0, twist=0, push=0)
class Score:
    def __init__(s, seconds, fps, seed=7, view='bust'): s.T, s.fps, s.view = seconds, fps, view; s.k = {}; s.cyc = []; s.taps = {}; s.blinks = []; s.r = np.random.default_rng(seed); s.cur = dict(CH); s.no_blink = []
    def to(s, t, d=.3, **kw):
        """Hold the present value until t, arrive at the new one at t+d."""
        for c, v in kw.items():
            L = s.k.setdefault(c, [[0., float(s.cur[c])]]); L[:] = [q for q in L if q[0] < t-1e-3] or [[0., float(s.cur[c])]]
            if t-L[-1][0] > .02: L.append([t, float(s.cur[c])])
            L.append([t+max(d, .034), float(v)]); s.cur[c] = float(v)
    def osc(s, t0, t1, hz, hz2=None, decay=0., phase=0., **amp): s.cyc.append(dict(t0=t0, t1=t1, hz=hz, hz2=hz2 or hz, decay=decay, phase=phase, amp=amp))
    def tap(s, ch, t, hold=.06, v=1.): s.taps.setdefault(ch, []).append([round(float(t), 3), round(float(hold), 3), round(float(v), 2)])
    def blink(s, t): s.blinks.append(round(float(t), 3))
    def dump(s): return dict(keys={c: [[round(a, 3), round(b, 4)] for a, b in L] for c, L in s.k.items()}, cycles=s.cyc, taps=s.taps, blinks=sorted(s.blinks), no_blink=s.no_blink)
def typing(s, a, b, rate=1.):
    t = a+.05
    while t < b-.05:
        n = s.r.choice([1, 1, 2, 3]); f = s.r.choice([1, 2, 3, 1, 2, 4, 0], p=[.24, .24, .16, .1, .1, .08, .08])
        for i in range(n): s.tap(f'k{int((f+i) % 5)}', t+i*.085/rate, s.r.choice([.05, .07, .16]))
        t += (n*.085+s.r.uniform(.08, .30))/rate
def steering(s, a, b, k=1.):
    t = a; x = s.cur['mouse_x']
    while t < b-.22:
        d = s.r.uniform(.12, .26); x = float(np.clip(x*.25+s.r.normal(0, 17*k), -30, 30)); s.to(t, d, mouse_x=x, mouse_y=float(s.r.normal(0, 4.5*k)))
        if s.r.random() < .5: s.tap('click', t+d+.03, .06)
        t += d+s.r.uniform(.10, .34)
def play(s, a, b, k=1, **_):
    s.to(a, .34, **GAME, eye_smile=0, wide=.0, brow=.0, brow_in=.12, open=0, round=0, blush=0, shrug_l=0, shrug_r=0, slump=0, root_x=0, hand_lift=0, mouse_lift=0, hand_x=0, hand_y=0, press_lips=0, wide_mouth=0); t = a+.45
    while t < b-.15:      # eyes dart over the screen, head follows a little
        gx, gy = GAME['gaze_x']+s.r.normal(0, .22), GAME['gaze_y']+s.r.normal(0, .14); s.to(t, .05, gaze_x=gx, gaze_y=gy); s.to(t+.06, .3, head_yaw=GAME['head_yaw']+(gx+.5)*9+s.r.normal(0, 1.2), head_pitch=GAME['head_pitch']+(gy-.5)*5, lean=-2+s.r.normal(0, 1.3), push=5+s.r.normal(0, 2), head_roll=-1.5+s.r.normal(0, 1.2)); t += s.r.uniform(.45, .95)
    steering(s, a+.15, b); typing(s, a+.12, b)
def watch(s, a, b, k=1, **_): play(s, a, b); s.to(a+.3, .4, push=6, brow_in=.25)
def startle(s, a, b, k=1, **_):
    n = b-a; s.to(a, .09, wide=1, brow=1, brow_in=0, shrug_l=24*k, shrug_r=24*k, slump=-9*k, head_pitch=s.cur['head_pitch']-6, open=.5, round=.65, smile=.1, hand_lift=14*k, mouse_lift=3); s.osc(a+.1, a+min(.5, n), 11, decay=5, shrug_l=2, shrug_r=2, head_yaw=.8)
    s.to(a+.32, .35, shrug_l=7, shrug_r=7, slump=0, hand_lift=0, mouse_lift=0, open=.2); s.to(a+max(.5, n-.3), .3, wide=.2, brow=.3, open=0, round=0, shrug_l=0, shrug_r=0); s.no_blink.append([a, a+.6])
def dodge(s, a, b, k=1, direction='left', **_):
    """See it, pull the other way for a blink of time, throw the body aside, hang there, come back."""
    g = -1 if direction == 'left' else 1; n = b-a; L = min(16.*k, 19.); hit = a+.15; hold = a+max(.72, n*.56); s.no_blink.append([a-.1, hold])
    s.to(a, .10, wide=1, brow=1, brow_in=0, gaze_x=-g*.35-.1, gaze_y=.15, lean=-g*3.5, root_x=-g*9, twist=-g*3, head_pitch=-2, shrug_l=14, shrug_r=14, open=.28, round=.5, smile=.1)
    s.to(hit, .20, lean=g*L, root_x=g*44*k, twist=g*9, head_yaw=g*9-6, head_roll=-g*2, head_pitch=4, slump=-6, push=3, shrug_l=31 if g < 0 else 23, shrug_r=23 if g < 0 else 31, open=.58, round=.6, smile=.0, hand_lift=18, mouse_x=g*(58 if g < 0 else 40), mouse_y=-8); s.tap('click', hit+.05, .22)
    s.osc(hit+.18, hold+.1, 9.5, decay=3.2, lean=.6, shrug_l=2, shrug_r=2, head_roll=.8)
    s.to(hit+.30, .20, hand_lift=0, shrug_l=14, shrug_r=14, gaze_x=-g*.5-.1, lean=g*(L-2)); typing(s, hit+.52, b, 1.35)
    s.to(hit+.54, max(.16, (hold-hit-.54)*.8), lean=g*(L+1.5), root_x=g*50*k, head_roll=-g*6, head_yaw=g*11-6, mouse_x=g*(54 if g < 0 else 32), mouse_y=2, open=.36, wide=.9, press_lips=0)
    if s.view == 'full': s.to(hit, .22, arm_l=g*(12 if g < 0 else -10), arm_r=g*(-10 if g < 0 else 12), leg_l=g*5, leg_r=-g*12, open=.5, smile=.3); s.to(hold, .4, arm_l=0, arm_r=0, leg_l=0, leg_r=0)
    s.to(hold, max(.3, (b-hold)*.66), lean=-g*2.5, root_x=0, twist=-2, head_yaw=-11, head_roll=1*g, head_pitch=4, slump=4, shrug_l=2, shrug_r=2, gaze_x=-.35, gaze_y=.35, mouse_x=-g*6, mouse_y=0, wide=.35, brow=.4, open=.14, round=.2, smile=.45); s.to(b-.12, .16, lean=0, head_roll=0)
def lean(s, a, b, k=1, direction='left', **_):
    g = -1 if direction == 'left' else 1; n = b-a; s.to(a, min(.4, n*.35), lean=g*10*k, twist=g*5, head_roll=-g*3, mouse_x=g*14); s.to(b-min(.5, n*.4), min(.45, n*.38), lean=0, twist=0, head_roll=0, mouse_x=0)
def look_camera(s, a, b, k=1, **_):
    """Eyes get there first, then the head, and the eyes settle back to centre. A blink hides the swing."""
    n = min(.42, max(.25, b-a)); s.to(a, .07, gaze_x=.45 if s.cur['head_yaw'] < 0 else -.45, gaze_y=-.12); s.blink(a+.07); s.to(a+.07, n, **{q: CAM[q] for q in ('head_yaw', 'head_pitch', 'head_roll', 'lean', 'twist', 'push')}); s.to(a+.12, n-.03, gaze_x=0, gaze_y=0, wide=.1, brow=.25, smile=.6, open=0, round=0)
def laugh(s, a, b, k=1, soft=False, **_):
    n = b-a; k = k*(.6 if soft else 1); hz = 4.9; _arms(s, a, b, k); e = a+n*.74
    s.to(a, .13, smile=1.15, open=.74*k, round=0, wide_mouth=.4, eye_smile=1, blink=.97 if not soft else .6, blush=1, brow=.6, brow_in=0, wide=0, shrug_l=19*k, shrug_r=19*k, head_pitch=-10*k, slump=-4, teeth=1, tongue=.3); s.no_blink.append([a-.05, b])
    s.osc(a+.05, b-.03, hz, hz*.80, decay=.35, phase=-.25, shrug_l=11*k, shrug_r=11*k, open=.22*k, head_pitch=2.6*k, slump=5*k, breath=1.1); s.osc(a+.05, b, 1.0, lean=3.0*k, head_roll=4.5*k, head_yaw=2)
    s.to(a+n*.42, .25, head_pitch=5*k, lean=2); s.to(e, min(.35, n*.24), blink=.0, eye_smile=.6, open=.34*k, shrug_l=7, shrug_r=7, head_pitch=0, slump=1); s.to(b-.08, .16, open=.0, smile=.9, lean=0, head_roll=0, shrug_l=2, shrug_r=2)
def _arms(s, a, b, k): s.view == 'full' and s.osc(a+.05, b, 2.4, arm_l=9*k, arm_r=-9*k, leg_r=5*k, root_y=5)
def giggle(s, a, b, k=1, **_): laugh(s, a, b, k, soft=True)
def smile(s, a, b, k=1, **_): s.to(a, .3, smile=.5+.5*k, eye_smile=.5*k, blush=.45, brow=.25, head_roll=2.5, open=0, wide_mouth=.1); s.to(b-.25, .3, head_roll=0)
def speak(s, a, b, k=1, mouth=None, **_):
    s.to(a, .16, smile=.72, eye_smile=.34, blink=0, blush=.45, brow=.35, wide_mouth=.1, press_lips=0, tongue=0)
    if not mouth:
        t = a+.06
        while t < b-.15: s.to(t, .07, open=float(s.r.uniform(.25, .6)), round=float(s.r.choice([0, 0, .6]))); s.to(t+.1, .07, open=.08); t += s.r.uniform(.17, .22)
        s.to(b-.1, .1, open=0, round=0); return
    for c, L in mouth['keys'].items():
        q = s.k.setdefault(c, [[0., float(s.cur[c])]]); q[:] = [x for x in q if x[0] < L[0][0]-1e-3]; q.extend([list(map(float, x)) for x in L]); s.cur[c] = float(L[-1][1])
    W = mouth['words']; sg = 1
    for i, (w0, w1, w, st) in enumerate(W):      # head and brows land on the stressed words
        if st: s.to(w0-.05, .11, head_pitch=3.4, brow=.85, head_roll=sg*4, head_yaw=1+sg*3.5); s.to(w0+.13, .2, head_pitch=-1.2, brow=.3); sg = -sg
    if len(W) > 4: m = W[-4][0]; s.to(m-.08, .2, shrug_l=27, shrug_r=27, head_roll=-6.5, lean=3, brow=1.1, head_pitch=-4); s.osc(m, W[-1][1]+.25, 4.6, decay=.6, shrug_l=6, shrug_r=6, slump=3); s.to(W[-1][1]-.06, .28, shrug_l=3, shrug_r=3, lean=0, head_roll=0, brow=.3, head_pitch=0, eye_smile=.9, smile=1)
    s.blink(W[len(W)//3][0]); s.to(b, .1, open=0, round=0, wide_mouth=0, press_lips=0)
def sigh(s, a, b, k=1, **_):
    n = b-a; s.to(a, n*.30, shrug_l=19*k, shrug_r=19*k, slump=-9, breath=2.6, head_pitch=-4, open=.12, blink=.15, eye_smile=.2, smile=.6); s.to(a+n*.34, n*.38, shrug_l=-9, shrug_r=-9, slump=15*k, breath=-.8, head_pitch=7, open=.30, round=.55, blink=.62, blush=.3, wide_mouth=0, lean=.5); s.to(a+n*.80, n*.2, open=0, round=0, blink=0, eye_smile=0, breath=0, smile=.55); s.no_blink.append([a+n*.3, b])
def sit_up(s, a, b, k=1, **_): s.to(a, min(.45, b-a), lean=0, twist=0, slump=-8, shrug_l=0, shrug_r=0, head_roll=0, push=0, head_pitch=0, blink=0, open=0, round=0); s.to(b-.05, .25, slump=0)
def nod(s, a, b, k=1, **_): n = b-a; s.to(a, .15, smile=.65); s.osc(a, b, 2/n, phase=0, head_pitch=6.5*k); s.to(b-.1, .1, head_pitch=s.cur['head_pitch'])
def shake(s, a, b, k=1, **_): s.to(a, .2, brow_in=.5, smile=.3); s.osc(a, b, 2.2, decay=.5, head_yaw=10*k, head_roll=1.5)
def shrug(s, a, b, k=1, **_): n = b-a; s.to(a, n*.3, shrug_l=27*k, shrug_r=27*k, head_roll=5, brow=.8, smile=.35, press_lips=.3); s.to(a+n*.6, n*.35, shrug_l=0, shrug_r=0, head_roll=0, brow=.1)
def tilt(s, a, b, k=1, direction='right', **_): g = -1 if direction == 'left' else 1; s.to(a, .35, head_roll=g*10*k, brow=.4); s.to(b-.3, .3, head_roll=0)
def look_side(s, a, b, k=1, direction='left', **_): g = -1 if direction == 'left' else 1; s.to(a, .07, gaze_x=g*.9); s.to(a+.08, .35, head_yaw=g*19*k, twist=g*3); s.to(a+.2, .3, gaze_x=g*.35); s.to(b-.3, .3, head_yaw=0, gaze_x=0, twist=0)
def think(s, a, b, k=1, **_): s.to(a, .3, gaze_x=.5, gaze_y=-.9, head_roll=5, head_pitch=-4, brow=.5, brow_in=.2, press_lips=.4, smile=.3); s.to(b-.3, .3, gaze_x=0, gaze_y=0, head_roll=0, head_pitch=0, press_lips=0, brow=0)
def sad(s, a, b, k=1, **_): s.to(a, .45, brow_in=1, brow=.1, smile=-.7*k, gaze_y=.5, head_pitch=8, slump=10, shrug_l=-5, shrug_r=-5, blink=.25); s.to(b-.3, .3, brow_in=0, smile=.4, head_pitch=0, slump=0, shrug_l=0, shrug_r=0, blink=0)
def angry(s, a, b, k=1, **_): s.to(a, .2, brow=-.75*k, brow_tilt=1*k, smile=-.5, head_pitch=5, push=6, shrug_l=7, shrug_r=7, blink=.16, press_lips=.5); s.osc(a+.2, b, 10, head_yaw=.5); s.to(b-.3, .3, brow=0, brow_tilt=0, smile=.4, head_pitch=0, push=0, shrug_l=0, shrug_r=0, blink=0, press_lips=0)
def surprised(s, a, b, k=1, **_): s.to(a, .12, wide=1, brow=1.1, open=.55*k, round=.55, smile=.2, head_pitch=-4, shrug_l=10, shrug_r=10); s.to(b-.3, .3, wide=0, brow=0, open=0, round=0, smile=.5, head_pitch=0, shrug_l=0, shrug_r=0); s.no_blink.append([a, a+.5])
def wink(s, a, b, k=1, **_): s.to(a, .08, blink_r=1, eye_smile=.6, smile=1, head_roll=5); s.to(a+max(.25, (b-a)*.5), .12, blink_r=0, eye_smile=0, head_roll=0)
def blink(s, a, b, k=1, **_): s.blink(a+.05)
def sway(s, a, b, k=1, **_): s.to(a, .3, smile=.85, eye_smile=.4, blush=.4); s.osc(a, b, 1.5, lean=7*k, head_roll=5*k, shrug_l=4, shrug_r=-4); s.to(b-.1, .1, eye_smile=0)
def idle(s, a, b, k=1, **_): pass
def cheer(s, a, b, k=1, **_): s.to(a, .2, arm_l=14, arm_r=-14, smile=1.1, open=.7, root_y=-8, squash=0); s.osc(a, b, 2.6, arm_l=12*k, arm_r=-12*k, root_y=7); s.to(b-.25, .25, arm_l=0, arm_r=0, root_y=0)
def wave(s, a, b, k=1, **_): s.to(a, .25, arm_r=-8, smile=.9); s.osc(a+.1, b, 2.5, arm_r=17*k, fore_r=10); s.to(b-.25, .25, arm_r=0)
def jump(s, a, b, k=1, **_): n = b-a; s.to(a, n*.22, slump=26, arm_l=-16, arm_r=16); s.to(a+n*.24, n*.24, root_y=-130*k, slump=-10, arm_l=18, arm_r=-18, leg_l=10, leg_r=-10, open=.8, smile=1); s.to(a+n*.5, n*.22, root_y=0, leg_l=0, leg_r=0); s.to(a+n*.72, n*.1, slump=22); s.to(a+n*.84, n*.16, slump=0, arm_l=0, arm_r=0)
def step(s, a, b, k=1, **_): s.osc(a, b, 1.6, leg_l=9*k, leg_r=-9*k, lean=2.5, root_x=9, arm_l=7, arm_r=7); s.osc(a, b, 3.2, root_y=-6)
ACT = {n: globals()[n] for n in 'play watch startle dodge lean look_camera laugh giggle smile speak sigh sit_up nod shake shrug tilt look_side think sad angry surprised wink blink sway idle cheer wave jump step'.split()}
HANDS_BUSY = {'laugh', 'giggle', 'speak', 'look_camera', 'smile', 'sigh', 'nod', 'sit_up'}
def perform(script, fps, mouth=None, seed=7, base=None):
    """Returns the full score. The renderer reads only this, so the same motion.json always gives the same clip."""
    s = Score(script['seconds'], fps, seed, script['view']); B = script['beats']; say = 0; s.cur.update(base or {}); [s.k.__setitem__(c, [[0., float(v)]]) for c, v in (base or {}).items()]
    if script['view'] == 'full': s.osc(0, script['seconds'], 1.05, arm_l=3.5, arm_r=-3.5, leg_r=3, lean=.8, root_y=2)
    if script['view'] == 'bust' and B and B[0]['action'] in ('play', 'watch', 'dodge', 'startle'):
        for c, v in GAME.items(): s.cur[c] = v; s.k[c] = [[0., float(v)]]
    for i, b in enumerate(B):
        m = None
        if b['action'] == 'speak' and mouth: m = mouth[min(say, len(mouth)-1)]; say += 1
        ACT[b['action']](s, b['start'], b['end'], k=b.get('intensity', 1), direction=b.get('direction', 'left'), mouth=m)
        if script['view'] == 'bust' and b['action'] in HANDS_BUSY and b['end']-b['start'] > .6: typing(s, b['start']+.2, b['end'], .35)
    t = 1.1; r = s.r       # natural blinks where nothing else uses the lids
    while t < s.T-.2:
        if not any(a-.05 <= t <= e+.1 for a, e in s.no_blink) and all(abs(t-x) > .7 for x in s.blinks): s.blink(t); t += r.uniform(1.7, 3.4)
        else: t += .25
    s.osc(0, s.T, .29, breath=.85); return s.dump()
def sample(score, seconds, fps):
    """Evaluate every channel for every frame."""
    N = round(seconds*fps); t = np.arange(N)/fps; C = {k: np.full(N, float(v)) for k, v in CH.items()}
    for c, L in score['keys'].items():
        L = sorted(L); x = [L[0]]
        for q in L[1:]:
            if q[0]-x[-1][0] > 1e-3: x.append(q)
            else: x[-1] = q
        x = np.array(x); C[c] = np.full(N, x[0, 1]) if len(x) == 1 else PchipInterpolator(x[:, 0], x[:, 1])(np.clip(t, x[0, 0], x[-1, 0]))
    for o in score.get('cycles', []):
        u = t-o['t0']; n = o['t1']-o['t0']; on = (u >= 0) & (u <= n); f = o['hz']*u+(o['hz2']-o['hz'])*u*u/(2*max(n, .01)); e = np.exp(-o['decay']*u)*np.clip(u/.12, 0, 1)*np.clip((n-u)/.16, 0, 1)*on
        for c, a in o['amp'].items(): C[c] = C[c]+a*e*np.sin(2*np.pi*(f+o['phase']))
    for c, L in score.get('taps', {}).items():
        for at, hold, v in L:
            u = t-at; up = np.clip((u+.05)/.05, 0, 1)*np.clip((hold+.07-u)/.07, 0, 1); raise_ = -.5*np.exp(-((u+.085)/.034)**2); C[c] = np.maximum(C[c], v*up)+np.where(C[c] < .05, raise_, 0)
    for b in score.get('blinks', []): u = t-b; C['blink'] = np.maximum(C['blink'], np.clip((u+.01)/.075, 0, 1)*np.clip((.235-u)/.12, 0, 1))
    w = lambda f, p: np.sin(2*np.pi*f*t+p)+.5*np.sin(2*np.pi*f*2.3*t+p*1.7)
    for c, a, f, p in (('head_yaw', .45, .31, 1), ('head_pitch', .35, .37, 2), ('head_roll', .4, .23, 3), ('lean', .25, .19, 4), ('hand_x', .5, .4, 5)): C[c] = C[c]+a*w(f, p)
    C['open'] = np.clip(C['open'], 0, 1.1); C['blink'] = np.clip(C['blink'], 0, 1); return [dict(zip(C, map(float, v))) for v in zip(*C.values())]
