"""What the metal needs to know from a filmed picture: where the wells and the lit parts are, and how the three knobs stand.
    python3 prep.py <takes> <take> <picture of the ad> <out mat.png>      prints density contrast level (0 to 1), read off the lamps round the knobs"""
import math, sys, cv2, numpy as np
from film import Cuts, lit, ss
im, _ = Cuts(sys.argv[1], sys.argv[2]).picture(int(sys.argv[3])); f, k = lit(im); S = im.shape[1] / 1120; well = 1 - ss(.036, .062, f.max(2)); vals = []
for cx in (62, 142, 222):
    cv2.circle(well, (round(cx * S), round(661.5 * S)), round(25.5 * S), 0, -1); span = math.pi * 1.5 / 13; v = []
    for i in range(13): a = math.pi * 1.25 + span * (i + .5); x, y = cx + 20.7 * math.sin(a), 661.5 - 20.7 * math.cos(a); v.append(f[round(y * S) - 1:round(y * S) + 2, round(x * S) - 1:round(x * S) + 2].max())
    vals.append((sum(q > .4 for q in v) - 1) / 12)
cv2.imwrite(sys.argv[4], cv2.resize((np.stack([0 * k, well, k], 2) * 255 + .5).astype(np.uint8), (1680, 1080), interpolation=cv2.INTER_AREA)); print(*(round(v, 3) for v in vals))
