"""The pictures ArtFreq plays for the drop: a right hand draws a line, then opens. One picture per
film frame, covering the whole canvas (time across, frequency up), near = bright = loud.

    python3 hand_film.py <makehuman dir> <out dir> [frames, comma separated]   -> <out>/f0218.png ..."""
import os, sys, math
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hand import Hand
from hand_depth import DepthCam, W, H

BEAT = 60 / 124 * 30                       # frames
DROP, OPEN, CLOSE, END = 15, 19, 23, 25    # beats
SIZE = .68                                 # hand length / canvas height
ASP = W / H
X0, X1 = .25, .25                          # the painted line ends at X0; the finger draws X1 more
DOWN = 17                                  # the playhead (2 bars across, from the drop) reaches the waiting finger here

DRAW = dict(curl=[(10, 15, 20), (-9, 8, 5), (64, 80, 45), (70, 84, 46), (76, 84, 48)], spread=(0, 2, 0, 0, 0), thumb=(0, -25))
WIDE = dict(curl=[(-8, 0, -5), (-14, 4, 3), (-16, 4, 3), (-14, 6, 4), (-12, 6, 5)], spread=(0, 13, 2, -10, -24), thumb=(0, 12))
SOFT = dict(curl=[(-4, 2, -2), (-7, 6, 4), (-9, 6, 4), (-7, 7, 4), (-4, 8, 6)], spread=(0, 10, 1, -8, -18), thumb=(0, 4))


def smooth(x): x = min(max(x, 0), 1); return x * x * x * (x * (6 * x - 15) + 10)
def out_back(x, s=1.4): x = min(max(x, 0), 1) - 1; return x * x * ((s + 1) * x + s) + 1
def blend(a, b, t):
    A, B = np.array(a['curl'], float), np.array(b['curl'], float)
    return dict(curl=A + (B - A) * t, spread=np.array(a['spread']) * (1 - t) + np.array(b['spread']) * t, thumb=np.array(a['thumb']) * (1 - t) + np.array(b['thumb']) * t)


def rot(ax, a):
    a = math.radians(a); c, s = math.cos(a), math.sin(a)
    return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), 'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[ax]


def path(b):
    """The fingertip on the canvas (0..1 across, 0..1 up) at beat b: from the moment the playhead reaches
    it, it draws at the playhead's own speed."""
    x = min(max((b - DROP) / 8, X0), X0 + X1); return x, wave(x)


def wave(x): u = np.clip((x - X0) / X1, 0, 1.2); return .655 + .06 * np.sin(u * 4 * np.pi) * np.clip(u / .6, 0, 1) ** 1.2


def pose_at(b):
    o = out_back((b - OPEN) / 1.1, 1.7) if b >= OPEN else 0
    p = blend(DRAW, WIDE, o)
    if b > OPEN + 1:                                             # relax, then a finger at a time on the eighths
        k = smooth((b - OPEN - 1) / 1.0) * (1 - smooth((b - CLOSE) / 1.5)); p = blend(p, SOFT, .8 * smooth((b - OPEN - 1) / 1.0))
        for f in (4, 3, 2, 1):
            c = OPEN + 1.5 + (4 - f) * .5; q = math.exp(-((b - c) / .22) ** 2) + math.exp(-((b - c - 2) / .22) ** 2)
            p['curl'][f] = p['curl'][f] + np.array([20, 20, 10]) * (.25 if f == 1 else .55) * q * k   # the index stays at the end of its line
    beat = math.exp(-((b % 1) / .28)) if b >= DOWN - .02 else 0
    tilt = 5 - 4 * beat * (1 - min(o, 1)) - 5 * o; roll = 4 - 6 * o + 5 * math.sin((b - OPEN) * .8) * min(1, max(0, o)) * .6
    return p, 26 - 12 * o, tilt, roll


class Film:
    def __init__(s, d): s.h = Hand(d); s.cam = DepthCam(s.h); s.tip = None

    def verts(s, b):
        p, rz, tilt, roll = pose_at(b); P = s.h.pose(**p) * np.array([-1, 1, 1.]); P = P - np.array([0, .5, 0])
        return P @ (rot('z', rz) @ rot('x', tilt) @ rot('y', roll)).T

    def depth(s, b):
        P = s.verts(b)
        ref = s.verts(min(b, OPEN - 1e-3))
        if s.tip is None:                                        # the fingertip: the farthest vertex along the pointing finger
            q = s.verts(DROP); s.tip = int(np.argmax(q[:, 1] - .7 * q[:, 0]))
        x, y = path(min(b, OPEN)); c = np.array([x * ASP, y]) / SIZE - ref[s.tip, :2]
        o = smooth((b - OPEN) / 1.5); c = c + np.array([-.02, -.07]) * o   # the open hand sits nearer the middle
        P = P + np.array([c[0], c[1], 0]); Hh = 1 / SIZE
        z = s.cam.shoot(P, ASP / 2 * Hh, .5 * Hh, Hh); return z, (P[s.tip, 0] / Hh / ASP, P[s.tip, 1] / Hh), P[:, :2].mean(0) / Hh

    def picture(s, b, lo=-.20, hi=.17, floor=.27, only_hand=False):
        z, tip, mid = s.depth(b); v = floor + (1 - floor) * np.clip((z - lo) / (hi - lo), 0, 1) ** 1.15; v = np.where(np.isnan(z), 0, v)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u, w = (xx + .5) / W, 1 - (yy + .5) / H
        k = np.clip(w / .19, 0, 1); v = v * (k * k * (3 - 2 * k)) ** .7   # the arm sinks into the low end
        if only_hand: return v
        px, py = path(min(b, OPEN)); sl = np.gradient(wave(u[0]), u[0]) / ASP; d = np.abs(w - wave(u)) / np.sqrt(1 + sl ** 2)
        line = .97 * np.exp(-.5 * (d / .0062) ** 2) * np.clip((px - u) / .006, 0, 1)
        rip = np.zeros_like(u)
        t = b - OPEN
        if t > 0:
            r = np.hypot((u - mid[0] / ASP) * ASP, w - mid[1]); away = np.clip((cv2.distanceTransform((v < .05).astype(np.uint8), cv2.DIST_L2, 5) / H - .015) / .05, 0, 1)   # it never touches the hand
            for lag, a in ((0, .42),):                           # one wave leaves the hand as it opens
                if t > lag: rip = np.maximum(rip, a * np.exp(-(t - lag) * .62) * np.exp(-((r - .30 - .40 * (t - lag)) / .017) ** 2) * min(1, (t - lag) * 4) * away)
        return np.maximum(np.maximum(v, line), rip * (v < .05))


if __name__ == '__main__':
    d, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); f = Film(d)
    if len(sys.argv) > 3 and sys.argv[3] == 'still':             # hand.png: what stays on the canvas when the 3D has gone back in
        cv2.imwrite(f'{out}/hand.png', (np.clip(f.picture(CLOSE + 1, only_hand=True), 0, 1) * 255 + .5).astype(np.uint8)); sys.exit()
    fr = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else range(round(DROP * BEAT) - 2, round(END * BEAT) + 2)
    for i in fr: cv2.imwrite(f'{out}/f{i:04d}.png', (np.clip(f.picture(i / BEAT), 0, 1) * 255 + .5).astype(np.uint8))
