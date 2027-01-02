"""Shared helpers."""
import json, os
from pathlib import Path
import cv2, numpy as np
ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(os.environ.get('CHARACTER_MOTION_HOME', Path.home()/'.cache/character-motion'))
class Fail(Exception): pass
def config(name): return json.loads((ROOT/'config'/f'{name}.json').read_text(encoding='utf-8'))
def read_rgba(f):
    f = Path(f)
    if not f.exists(): raise Fail(f'Không thấy ảnh {f}')
    im = cv2.imdecode(np.fromfile(f, np.uint8), cv2.IMREAD_UNCHANGED)
    if im is None: raise Fail(f'Không đọc được ảnh {f} (nhận PNG, JPG, WebP)')
    if im.dtype == np.uint16: im = (im/257).astype(np.uint8)
    if im.ndim == 2: im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    return np.dstack([im, np.full(im.shape[:2], 255, np.uint8)]) if im.shape[2] == 3 else im
def save_rgba(f, x):
    x = np.clip(np.round(x), 0, 255).astype(np.uint8); x[x[:, :, 3] == 0] = 0; cv2.imwrite(str(f), x)
def checker(h, w, s=16):
    y, x = np.mgrid[0:h, 0:w]; return np.repeat(np.where(((x//s)+(y//s)) % 2, 205., 245.)[..., None], 3, 2)
