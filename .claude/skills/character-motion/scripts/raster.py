"""Textured triangle meshes on the CPU. Each layer is drawn once into a UV buffer, so shared edges never blend twice."""
import numpy as np
from numba import njit, prange
@njit(cache=True, fastmath=True)
def uv_mesh(X, Y, U, V, ok, BU, BV, ox, oy):
    H, W = BU.shape
    for i in range(ok.shape[0]):
        for j in range(ok.shape[1]):
            if not ok[i, j]: continue
            for k in range(2):
                a = (i, j); b = (i, j+1) if k == 0 else (i+1, j+1); c = (i+1, j+1) if k == 0 else (i+1, j)
                ax, ay, bx, by, cx, cy = X[a]-ox, Y[a]-oy, X[b]-ox, Y[b]-oy, X[c]-ox, Y[c]-oy
                det = (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
                if abs(det) < 1e-6: continue
                r = 1/det
                y0 = max(0, int(np.ceil(min(ay, by, cy)-.001))); y1 = min(H-1, int(np.floor(max(ay, by, cy)+.001)))
                x0 = max(0, int(np.ceil(min(ax, bx, cx)-.001))); x1 = min(W-1, int(np.floor(max(ax, bx, cx)+.001)))
                for y in range(y0, y1+1):
                    for x in range(x0, x1+1):
                        s = ((x-ax)*(cy-ay)-(y-ay)*(cx-ax))*r; t = ((y-ay)*(bx-ax)-(x-ax)*(by-ay))*r
                        if s < -1e-4 or t < -1e-4 or s+t > 1.0001: continue
                        BU[y, x] = U[a]+s*(U[b]-U[a])+t*(U[c]-U[a]); BV[y, x] = V[a]+s*(V[b]-V[a])+t*(V[c]-V[a])
@njit(cache=True, fastmath=True, parallel=True)
def shade(tex, BU, BV, out, ox, oy, mode, k):
    """mode 0: premultiplied over. mode 1: shadow, darkens what is already there and leaves alpha alone."""
    h, w = tex.shape[0], tex.shape[1]; H, W = BU.shape
    for y in prange(H):
        for x in range(W):
            u = BU[y, x]
            if u < -1e8: continue
            v = BV[y, x]
            if u < 0 or v < 0 or u > w-1.001 or v > h-1.001: continue
            i = int(v); j = int(u); a = u-j; b = v-i; w0 = (1-a)*(1-b); w1 = a*(1-b); w2 = (1-a)*b; w3 = a*b
            al = tex[i, j, 3]*w0+tex[i, j+1, 3]*w1+tex[i+1, j, 3]*w2+tex[i+1, j+1, 3]*w3
            if al < .002: continue
            p = out[y+oy, x+ox]
            if mode == 1:
                q = 1-al*k
                for c in range(3): p[c] *= q
            else:
                for c in range(3):
                    p[c] = p[c]*(1-al)+tex[i, j, c]*w0+tex[i, j+1, c]*w1+tex[i+1, j, c]*w2+tex[i+1, j+1, c]*w3
                p[3] = p[3]*(1-al)+al
def draw(out, tex, X, Y, U, V, ok, mode=0, k=1.):
    H, W = out.shape[:2]; m = np.zeros(X.shape, bool); m[:-1, :-1] |= ok; m[1:, :-1] |= ok; m[:-1, 1:] |= ok; m[1:, 1:] |= ok
    if not m.any(): return
    x0 = max(0, int(X[m].min())-1); x1 = min(W, int(X[m].max())+2); y0 = max(0, int(Y[m].min())-1); y1 = min(H, int(Y[m].max())+2)
    if x1 <= x0 or y1 <= y0: return
    BU = np.full((y1-y0, x1-x0), -1e9, np.float32); BV = np.zeros_like(BU)
    uv_mesh(X.astype(np.float64), Y.astype(np.float64), U, V, ok, BU, BV, float(x0), float(y0)); shade(tex, BU, BV, out, x0, y0, mode, k)
