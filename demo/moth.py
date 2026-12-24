"""The picture that is dropped on the canvas in the demo: a moth, drawn here from curves (nobody else's picture).

    python3 moth.py moth.png"""
import sys
import cv2
import numpy as np
W, H, Q = 1600, 1200, 2


def bez(points, n=48):
    """A closed outline through the points (Catmull-Rom)."""
    p = np.float32(points); out = []
    for i in range(len(p)):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]; t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(out)


def fill(points, soft=1.2):
    m = np.zeros((H * Q, W // 2 * Q), np.uint8); cv2.fillPoly(m, [np.int32(points * Q * 16)], 255, cv2.LINE_AA, 4); return cv2.GaussianBlur(cv2.resize(m, (W // 2, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (0, 0), soft)


def lines(paths, width, soft=1.):
    m = np.zeros((H * Q, W // 2 * Q), np.uint8); [cv2.polylines(m, [np.int32(np.float32(p) * Q * 16)], False, 255, int(width * Q), cv2.LINE_AA, 4) for p in paths]; return cv2.GaussianBlur(cv2.resize(m, (W // 2, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (0, 0), soft)


def curve(a, b, bow, n=40):
    a, b = np.float32(a), np.float32(b); t = np.linspace(0, 1, n)[:, None]; s = np.float32([-(b - a)[1], (b - a)[0]]); return a + (b - a) * t + s * bow * 4 * t * (1 - t)


# the right half, mirrored at the end; x from the body's middle
fore = bez([(26, 430), (70, 330), (190, 205), (380, 105), (560, 62), (700, 66), (762, 110), (752, 190), (690, 290), (640, 380), (596, 470), (500, 540), (350, 560), (180, 545), (60, 520)])
hind = bez([(30, 520), (150, 548), (330, 568), (470, 590), (560, 660), (580, 770), (530, 880), (430, 960), (330, 985), (262, 1040), (212, 1118), (170, 1090), (166, 980), (120, 860), (60, 720), (28, 620)])
y, x = np.mgrid[0:H, 0:W // 2].astype(np.float32); f, h = fill(fore), fill(hind); root = np.float32([30, 480])
r = np.hypot(x - root[0], y - root[1]); far = lambda m: cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5)
def wing(m, reach):
    d = far(m); v = .38 + .5 * np.clip(r / reach, 0, 1) ** 1.2; v = v * (1 - .72 * np.exp(-((d - 44) / 13) ** 2)); return np.clip(v + .32 * np.exp(-(d / 16) ** 2), 0, 1) * m
veins_f = [curve(root, e, b) for e, b in (((700, 110), -.09), ((716, 214), -.05), ((650, 330), 0), ((590, 440), .04), ((470, 520), .06), ((300, 545), .05))]
veins_h = [curve((40, 545), e, b) for e, b in (((548, 690), -.05), ((540, 830), 0), ((430, 945), .04), ((300, 975), .06), ((205, 1090), .06))]
a = wing(h, 640) * (1 - .62 * lines(veins_h, 7)); b = wing(f, 760) * (1 - .62 * lines(veins_f, 7)); a = a * (1 - cv2.GaussianBlur(f, (0, 0), 9) * .75) * (1 - f) + b
for cx, cy, s in ((486, 268, 58), (372, 760, 66)):          # an eye on each wing
    q = np.hypot((x - cx) / 1.12, y - cy) / s; e = np.clip(1.5 - q, 0, 1); ring = np.where(q < .42, 1., np.where(q < .68, .02, np.where(q < 1., .95, .04))); ring = cv2.GaussianBlur(ring.astype(np.float32), (0, 0), 2.5); k = np.clip((1.24 - q) / .08, 0, 1); a = a * (1 - k) + ring * k
body = np.clip((1 - np.hypot(x / 34, (y - 640) / 250)) * 6, 0, 1) * (.72 + .28 * np.cos(y / 15)) ; thorax = np.clip((1 - np.hypot(x / 56, (y - 450) / 120)) * 6, 0, 1); head = np.clip((1 - np.hypot(x / 36, (y - 318) / 38)) * 6, 0, 1)
k = np.clip((1 - np.hypot(x / 44, (y - 640) / 262)) * 8, 0, 1); a = a * (1 - k) + body * k
for m, v in ((thorax, .95), (head, 1.)): a = a * (1 - m) + v * m
feel = lines([curve((14, 296), (190, 130), -.16)], 11) + lines([[p, p + np.float32([26 + 14 * np.sin(i / 7 * np.pi), 14])] for i, p in enumerate(curve((14, 296), (190, 130), -.16)[6:38:4])], 6); a = np.maximum(a, np.clip(feel, 0, 1) * .85)
im = np.concatenate([a[:, ::-1], a], 1); cv2.imwrite(sys.argv[1], (np.clip(im, 0, 1) * 255).astype(np.uint8))
