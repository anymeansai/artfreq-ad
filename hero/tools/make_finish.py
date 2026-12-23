"""The metal's finish as one tiling picture (R: brushed hairlines, G: unevenness, B: smudges), so the
renderer looks it up instead of working out noise for every ray."""
import numpy as np, cv2, os
rng = np.random.default_rng(4); n = 2048
def norm(a): a = a - a.mean(); a = a / (a.std() * 5) + .5; return np.clip(a, 0, 1)
def blur(a, sx, sy):
    p = 512; b = np.pad(a, p, mode='wrap'); b = cv2.GaussianBlur(b.astype(np.float32), (0, 0), sigmaX=max(sx, .01), sigmaY=max(sy, .01)); return b[p:-p, p:-p]
w = lambda: rng.normal(0, 1, (n, n)).astype(np.float32)
hair = sum(k * norm(blur(w(), sx, sy)) for k, sx, sy in ((1, .6, 160), (.8, 1.6, 90), (.5, 5, 140)))
blot = sum(k * norm(blur(w(), s, s)) for k, s in ((1, 120), (.6, 45), (.35, 14)))
smu = sum(k * norm(blur(w(), s, s * .8)) for k, s in ((1, 60), (.8, 22), (.5, 7)))
out = np.stack([norm(smu), norm(blot), norm(hair)], 2)   # cv2 writes BGR
cv2.imwrite(os.path.join(os.path.dirname(__file__), '..', 'assets', 'tex', 'finish.png'), (out * 255).astype(np.uint8))
