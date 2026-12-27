"""The face ArtFreq plays: MakeHuman's base head (CC0), near = bright, with eyes that can open.
    python3 face_open.py <makehuman dir> <out dir> [how open, 0..1 ...]       -> face-<100 x open>.png"""
import os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../hero/tools')
from face import Head, sleeping, shoot, DepthCam, H, W


def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def depths(d, opens):
    """depth of the head, and of the eyeballs alone, seen straight on, 2 times enlarged"""
    full, ball = Head(d), Head(d, ('helper-r-eye', 'helper-l-eye')); out = []
    for h in (full, ball): h.origin = full.head
    cam = DepthCam(full); P0 = sleeping(full, 1.); lo, hi = np.percentile(P0[:, 1], 6), P0[:, 1].max()
    zs = [shoot(cam, full, sleeping(full, 1 - o), 0, 0) for o in opens]
    P = ball.V.copy(); c = full.head + np.array([0, .4, 0]); q0 = (full.V - c); y0, y1 = np.percentile(q0[:, 1], 6), q0[:, 1].max(); zb = DepthCam(ball).shoot(P - c, 0, (y0 + y1) / 2, (y1 - y0) / .86)
    return zs, zb


def picture(z, zb, size=.97):
    CUT = .80; lo, hi = np.nanmin(z), np.nanmax(z); q = np.where(np.isnan(z), lo, z).astype(np.float32)
    shut = cv2.morphologyEx(q, cv2.MORPH_CLOSE, np.ones((15, 1), np.uint8)); s2 = np.where(shut - q > .02, shut, q); q2 = np.where(cv2.dilate((shut - q > .02).astype(np.uint8), np.ones((5, 5))) > 0, cv2.GaussianBlur(s2, (0, 0), 2.2), s2)      # the lips meet
    m = (q2 > CUT).astype(np.uint8); n, l, st, _ = cv2.connectedComponentsWithStats(m); m = (l == 1 + np.argmax(st[1:, 4])).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (181, 181))).astype(np.float32)
    v = np.clip((q2 - CUT) / (hi - CUT), 0, 1)
    def local(s): w = cv2.GaussianBlur(m, (0, 0), s) + 1e-3; return (v - cv2.GaussianBlur(v * m, (0, 0), s) / w) * m
    d = .62 * v + 1.3 * local(42) + 2.6 * local(13) + 2.2 * local(5); d = np.clip(d / np.percentile(d[m > 0], 99.5), 0, 1); d = .92 * d ** 1.05 * (.35 + .65 * ss(0, .16, v)); d = np.where(d > .56, .56 + .16 * np.tanh((d - .56) / .16), d)
    # the eyes: where the ball is in front, it gets an iris that shines, a thin dark rim, a small pupil and a glint
    ball = ~np.isnan(zb); vis = (ball & (np.abs(q - np.where(ball, zb, -9)) < .012)).astype(np.uint8); n, l, st, ce = cv2.connectedComponentsWithStats(ball.astype(np.uint8)); y, x = np.mgrid[0:H, 0:W].astype(np.float32); d0 = d.copy()
    for k in range(1, n):
        if st[k, 4] < 200: continue
        cx, cy = ce[k]; r0 = st[k, 2] / 2; me = ((l == k) & (vis > 0)).astype(np.float32); me = cv2.GaussianBlur(cv2.morphologyEx(me, cv2.MORPH_CLOSE, np.ones((3, 3))), (0, 0), .8)
        r = np.hypot(x - cx, y - cy + 1) / (r0 * .56); e = np.where(r < 1, .97 - .16 * ss(.45, .95, r), .50); e *= 1 - .9 * np.exp(-((r - 1.0) / .13) ** 2); e *= 1 - .92 * ss(.46, .36, r)
        g = np.hypot(x - cx + r0 * .15, y - cy + r0 * .13) / (r0 * .085); e = np.maximum(e, ss(1.3, .7, g)); d = d * (1 - me) + e * me
        rim = np.clip(cv2.GaussianBlur(cv2.dilate(me, np.ones((9, 9))), (0, 0), 2) - me, 0, 1); d = d * (1 - .75 * rim)                       # the lids' edge
    a = np.clip((cv2.GaussianBlur(m, (0, 0), 2) - .5) / .35 + .5, 0, 1); d = d * a
    ys, xs = np.where(m > 0); s = size * H / (ys.max() - ys.min()); w = int(round((xs.max() - xs.min()) * s / size)); M = np.float32([[s, 0, w / 2 - (xs.min() + xs.max()) / 2 * s], [0, s, H / 2 - (ys.min() + ys.max()) / 2 * s]])
    return np.clip(cv2.warpAffine(d.astype(np.float32), M, (w, H), flags=cv2.INTER_CUBIC), 0, 1)


if __name__ == '__main__':
    opens = [float(v) for v in sys.argv[3:]] or [1.]; zs, zb = depths(sys.argv[1], opens)
    for o, z in zip(opens, zs): p = picture(z, zb); cv2.imwrite(f'{sys.argv[2]}/face-{round(100 * o):03d}.png', (p * 255 + .5).astype(np.uint8)); print(o, p.shape)
