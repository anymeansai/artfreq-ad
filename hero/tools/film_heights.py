"""Every played picture's heights in one file.
    python3 film_heights.py <out.npz> <folder of the pictures> <wav> ...
ArtFreq plays every picture as loud as it safely can, so each recording is levelled by one number:
the one that puts its loud parts where the picture had them."""
import sys, os, re, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
from heights import heights

def one(a):
    w, d = a; e = heights(w, 960); n = re.search(r'(f\d{4})', os.path.basename(w)).group(1)
    v = cv2.resize(cv2.imread(f'{d}/{n}.png', 0).astype(np.float32) / 255, e.shape[::-1], interpolation=cv2.INTER_AREA)[::-1]
    db = 1 + 20 * np.log10(np.maximum(e, 1e-9)) / 40; m = v > .4; k = np.median(v[m] - db[m]); h = np.clip(db + k, 0, 1.02)
    return h, k, np.abs(h - v)[m].mean()

if __name__ == '__main__':
    out, d, ws = sys.argv[1], sys.argv[2], sorted(sys.argv[3:], key=os.path.basename)
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(one, [(w, d) for w in ws]))
    H = np.stack([r[0] for r in R]); np.savez(out, frames=np.array([int(re.search(r'f(\d{4})', os.path.basename(w)).group(1)) for w in ws]), h=(H * 60000).astype(np.uint16))
    print(H.shape, 'mean difference picture / played', round(float(np.mean([r[2] for r in R])), 4))
