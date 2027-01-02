#!/usr/bin/env python3
"""Enlarge part of an image with a pixel grid, so points and outlines can be read off it."""
import argparse, cv2, numpy as np
from common import read_rgba, checker
p = argparse.ArgumentParser(); p.add_argument('image'); p.add_argument('out'); p.add_argument('--crop', help='x,y,w,h'); p.add_argument('--step', type=int, default=50); p.add_argument('--width', type=int, default=1500); p.add_argument('--gamma', type=float, default=1)
a = p.parse_args(); im = read_rgba(a.image); H, W = im.shape[:2]; x, y, w, h = [int(v) for v in a.crop.split(',')] if a.crop else (0, 0, W, H)
c = im[y:y+h, x:x+w].astype(np.float32); al = c[..., 3:]/255; c = c[..., :3]*al+checker(*c.shape[:2])*(1-al); c = 255*(c/255)**a.gamma
k = a.width/w; c = cv2.resize(c.astype(np.uint8), None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
for v in range((x//a.step+1)*a.step, x+w, a.step):
    u = round((v-x)*k); cv2.line(c, (u, 0), (u, c.shape[0]), (255, 255, 0), 1); cv2.putText(c, str(v), (u+2, 12), 0, .42, (0, 0, 255), 1, cv2.LINE_AA)
for v in range((y//a.step+1)*a.step, y+h, a.step):
    u = round((v-y)*k); cv2.line(c, (0, u), (c.shape[1], u), (255, 255, 0), 1); cv2.putText(c, str(v), (2, u-3), 0, .42, (0, 0, 255), 1, cv2.LINE_AA)
cv2.imwrite(a.out, c)
