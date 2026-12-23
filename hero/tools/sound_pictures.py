"""The two pictures behind the ad's own ArtFreq sounds: the painted line, and the finished drawing.
    python3 sound_pictures.py <makehuman dir> <out>   -> <out>/line/e-pic/line.png, <out>/final/e-pic/final.png"""
import os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hand_film as h

d, out = sys.argv[1:3]
def save(name, v): os.makedirs(f'{out}/{name}/e-pic', exist_ok=True); cv2.imwrite(f'{out}/{name}/e-pic/{name}.png', (np.clip(v, 0, 1) * 255 + .5).astype(np.uint8))
save('final', h.Film(d).picture(h.CLOSE + 1))
save('line', np.repeat(.97 * np.exp(-.5 * ((1 - (np.arange(h.H) + .5) / h.H - .655) / .0062) ** 2)[:, None], h.W, 1))
