"""Depth of the face -> the picture both plug-ins get: near = bright, features pulled out, the face alone.
    python3 face_picture.py <head.npy> <out.png> <height 0..1> <width factor> <how far up 0..1>"""
import os, sys
import numpy as np, cv2
src, out, size, wide, up = sys.argv[1], sys.argv[2], *(float(x) for x in sys.argv[3:6]); CUT, FLOOR = .80, .12
z = np.load(src); lo, hi = np.nanmin(z), np.nanmax(z); q = np.where(np.isnan(z), lo, z).astype(np.float32); H, W = z.shape
shut = cv2.morphologyEx(q, cv2.MORPH_CLOSE, np.ones((15, 1), np.uint8)); shut = np.where(shut - q > .02, shut, q); shut = np.where(cv2.dilate((shut - q > .02).astype(np.uint8), np.ones((5, 5))) > 0, cv2.GaussianBlur(shut, (0, 0), 2.2), shut)   # lids and lips meet
q = shut; m = (q > CUT).astype(np.uint8); n, l, st, _ = cv2.connectedComponentsWithStats(m); m = (l == 1 + np.argmax(st[1:, 4])).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (181, 181))).astype(np.float32)
v = np.clip((q - CUT) / (hi - CUT), 0, 1); e = cv2.GaussianBlur(m, (0, 0), 1)
def local(s): w = cv2.GaussianBlur(m, (0, 0), s) + 1e-3; return (v - cv2.GaussianBlur(v * m, (0, 0), s) / w) * m
d = np.maximum(.85 * v + 1.5 * local(42) + 1.7 * local(13), .62 * v); d = np.clip(d / np.percentile(d[m > 0], 99.6), 0, 1) ** .92
ys, xs = np.where(m > 0); cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2; s = size * H / (ys.max() - ys.min()); M = np.float32([[s * wide, 0, W / 2 - cx * s * wide], [0, s, H * (.5 - up) - cy * s]])
d = cv2.warpAffine((FLOOR + (1 - FLOOR) * d).astype(np.float32), M, (W, H), flags=cv2.INTER_CUBIC); a = cv2.warpAffine(m, M, (W, H)); a = np.clip((cv2.GaussianBlur(a, (0, 0), 1.5) - .5) / .35 + .5, 0, 1)
cv2.imwrite(out, np.clip(d * a * 255, 0, 255).astype(np.uint8)); ys, xs = np.where(a > .5); print('across', xs.min() / W, xs.max() / W, 'up', 1 - ys.max() / H, 1 - ys.min() / H)
