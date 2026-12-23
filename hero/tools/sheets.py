# sheets.py <mp4> <outdir>: contact sheets of a video for review, every 4th frame, 24 to a sheet, plus consecutive strips
import sys, cv2, numpy as np, os
v, o = sys.argv[1:3]; os.makedirs(o, exist_ok=True); c = cv2.VideoCapture(v); F = []
while True:
    ok, f = c.read()
    if not ok: break
    F.append(f)
def lab(f, i, w): g = cv2.resize(f, (w, w * 16 // 9), interpolation=cv2.INTER_AREA); cv2.rectangle(g, (0, 0), (62, 20), (0, 0, 0), -1); cv2.putText(g, str(i), (4, 15), 0, .5, (255, 255, 255), 1); return g
def sheet(idx, cols, w, name):
    im = [lab(F[i], i, w) for i in idx if i < len(F)]
    while len(im) % cols: im.append(np.zeros_like(im[0]))
    cv2.imwrite(f'{o}/{name}.png', np.vstack([np.hstack(im[i:i + cols]) for i in range(0, len(im), cols)]))
for a in range(0, 450, 72): sheet(range(a, min(a + 72, 450), 4), 9, 210, f'sheet-{a:03d}-{min(a + 71, 449):03d}')
for n, a, s in (('open', 0, 1), ('explode', 158, 1), ('drop', 214, 2), ('handopens', 272, 2), ('slam', 340, 2)): sheet(range(a, a + 16 * s, s), 8, 236, 'strip-' + n)
print(len(F), 'frames')
