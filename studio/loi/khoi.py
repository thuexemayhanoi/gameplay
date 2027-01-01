"""Khối cơ bản và tệp cảnh .gpv cho máy dựng C++ (studio/may/dung.cpp)."""
import struct
import numpy as np

NHUA, SAN, LONG, SANG, SOC, MATVL, KIMLOAI, BANG, DAANH, TOC, VAI, DAT = range(12)
HOP, CAU, TRU, NON, XUYEN, PHALE, _, VAY = range(8)


def mau(h):
    """'#rrggbb' sang màu tuyến tính."""
    if not isinstance(h, str):
        return np.asarray(h, np.float32)
    return np.array([(int(h[i:i + 2], 16) / 255) ** 2 for i in (1, 3, 5)], np.float32)


def quay(rx=0, ry=0, rz=0):
    """Ma trận Ry·Rx·Rz; nhận số hoặc mảng (N,), trả (N,3,3) hoặc (3,3)."""
    rx, ry, rz = np.broadcast_arrays(*(np.asarray(v, float) for v in (rx, ry, rz)))
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    return np.stack([cy * cz + sy * sx * sz, -cy * sz + sy * sx * cz, sy * cx,
                     cx * sz, cx * cz, -sx,
                     -sy * cz + cy * sx * sz, sy * sz + cy * sx * cz, cy * cx], -1).reshape(rx.shape + (3, 3))


def khoi(hinh, p, s, m, vl=NHUA, r=.03, R=None, ex=(0, 0)):
    """Một khối đứng yên -> (23,); p hoặc R có trục thời gian -> (N,23)."""
    p = np.asarray(p, np.float32)
    R = np.eye(3) if R is None else np.asarray(R)
    n = p.shape[:-1] or R.shape[:-2]
    o = np.zeros(n + (23,), np.float32)
    o[..., [0, 1, 2, 4, 5, 6, 8, 9, 10]] = R.reshape(R.shape[:-2] + (9,))
    o[..., [3, 7, 11]] = p
    o[..., 12:15] = s
    o[..., 15] = r
    o[..., 16:19] = mau(m)
    o[..., 19] = vl
    o[..., 20] = ex[0]
    o[..., 21] = ex[1]
    o[..., 22] = hinh
    return o


def dat_nhom(nhom, p, R=None, co=1.0):
    """Đặt cả nhóm khối (k,23) vào vị trí p, xoay R, cỡ co. p (N,3) hoặc R (N,3,3) cho nhóm động -> (N,k,23)."""
    nhom = np.atleast_2d(np.asarray(nhom, np.float32))
    p = np.asarray(p, np.float32)
    R = np.eye(3, dtype=np.float32) if R is None else np.asarray(R, np.float32)
    co = np.asarray(co, np.float32)
    n = np.broadcast_shapes(p.shape[:-1], R.shape[:-2], co.shape)
    A = nhom[:, [0, 1, 2, 4, 5, 6, 8, 9, 10]].reshape(-1, 3, 3)
    T = nhom[:, [3, 7, 11]]
    o = np.broadcast_to(nhom, n + nhom.shape).copy()
    Rk = R[..., None, :, :]
    o[..., [0, 1, 2, 4, 5, 6, 8, 9, 10]] = (Rk @ A).reshape(n + (len(nhom), 9)) if R.ndim > 2 else np.broadcast_to((Rk @ A).reshape(len(nhom), 9), n + (len(nhom), 9))
    c = co[..., None, None] if co.ndim else co
    o[..., [3, 7, 11]] = (Rk @ (T * c)[..., None])[..., 0] + p[..., None, :]
    o[..., 12:16] *= c
    return o


def muot(x, k):
    """Làm mượt bằng cửa sổ Hann, giữ mép."""
    w = np.hanning(k + 2)[1:-1]
    w /= w.sum()
    p = np.pad(x, [(k // 2, k - 1 - k // 2)] + [(0, 0)] * (x.ndim - 1), 'edge')
    return np.apply_along_axis(lambda c: np.convolve(c, w, 'valid'), 0, p)


class Canh:
    """Gom khối tĩnh, khối động theo khung, hạt, khuôn mặt, máy quay rồi ghi ra tệp."""

    def __init__(self, W, H, n, mt):
        self.W, self.H, self.n, self.mt = W, H, n, np.asarray(mt, np.float32)
        self.tinh, self.dong, self.hat, self.mat, self.anh = [], [], [], [], []

    def them(self, *ks):
        for k in ks:
            self.tinh.append(np.atleast_2d(k))

    def them_dong(self, k, a=0, b=None):
        """k: (N,23) hoặc (N,q,23) cho khung a..b."""
        k = np.asarray(k, np.float32)
        self.dong.append((a, a + len(k) if b is None else b, k[:, None] if k.ndim == 2 else k))

    def them_hat(self, f, h):
        """h: (q,10) hạt của riêng khung f."""
        if 0 <= f < self.n and len(h):
            self.hat.append((f, np.asarray(h, np.float32).reshape(-1, 10)))

    def them_anh(self, a):
        self.anh.append(np.asarray(a, np.uint8))
        return len(self.anh) - 1

    def ghi(self, tep, cam):
        """cam: (N,16) theo CamF trong dung.cpp."""
        tinh = np.concatenate(self.tinh) if self.tinh else np.zeros((0, 23), np.float32)
        hat = [[] for _ in range(self.n)]
        for f, h in self.hat:
            hat[f].append(h)
        mat = np.stack(self.mat, 1).astype(np.float32) if self.mat else np.zeros((self.n, 0, 28), np.float32)
        with open(tep, 'wb') as F:
            F.write(struct.pack('<4s5i', b'GPV2', self.W, self.H, self.n, len(tinh), len(self.anh)) + self.mt.astype('<f4').tobytes())
            for a in self.anh:
                F.write(struct.pack('<2i', a.shape[1], a.shape[0]) + a.tobytes())
            F.write(tinh.astype('<f4').tobytes())
            bang = F.tell()
            F.write(b'\0' * 8 * self.n)
            vt = []
            for f in range(self.n):
                vt.append(F.tell())
                ks = [k[f - a] for a, b, k in self.dong if a <= f < b and f - a < len(k)]
                k = np.concatenate(ks) if ks else np.zeros((0, 23), np.float32)
                k = k[np.abs(k[:, 12]) > 1e-5]
                h = np.concatenate(hat[f]) if hat[f] else np.zeros((0, 10), np.float32)
                F.write(cam[f].astype('<f4').tobytes() + struct.pack('<3i', len(k), len(h), mat.shape[1]))
                F.write(k.astype('<f4').tobytes() + h.astype('<f4').tobytes() + mat[f].tobytes())
            F.seek(bang)
            F.write(np.array(vt, '<u8').tobytes())
