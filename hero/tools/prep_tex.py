"""Splits the real window (a snapshot of the plug-in's editor, tools/adreel --takes e-ui,e-density,
e-states)
into the maps the 3D materials use. Nothing is redrawn: `emit` keeps the snapshot's own pixels where
the interface is lit (text, icons, LEDs), `mat` says what the metal is made of.

    python3 prep_tex.py <takes> [line brush final grid]
"""
import json, sys, os
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
T = sys.argv[1]; OUT = os.path.join(os.path.dirname(__file__), '..', 'assets', 'tex'); os.makedirs(OUT, exist_ok=True)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def window(file, name, mats=False):
    im = np.asarray(Image.open(f'{T}/{file}').convert('RGB')).astype(np.float32) / 255
    S = im.shape[1] / 1120
    mx, mn = im.max(2), im.min(2); sat = (mx - mn) / np.maximum(mx, 1e-3)
    lit = ss(.30, .50, mx) + ss(.45, .7, sat) * ss(.18, .4, mx); lit = np.clip(lit, 0, 1)   # text, icons, LEDs, lamps
    well = 1 - ss(.036, .062, mx)                                      # the dark wells, bezels and outlines
    yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]].astype(np.float32) / S
    for cx in (62, 142, 222):                                          # the knobs are built in 3D: bare metal under them
        d = np.hypot(xx - cx, yy - 661.5); k = 1 - ss(24.5, 26.5, d); lit *= 1 - k; well *= 1 - k
    x, y, w, h = 24, 688, 76, 18                                       # Density's value: a decal of its own, it changes
    a = (slice(int(y * S), int((y + h) * S)), slice(int(x * S), int((x + w) * S))); lit[a] = 0; well[a] = 0
    Image.fromarray((im * lit[..., None] * 255 + .5).astype(np.uint8)).save(f'{OUT}/emit-{name}.png', compress_level=4)
    m = np.stack([lit, well, np.zeros_like(lit)], 2)
    Image.fromarray((m * 255 + .5).astype(np.uint8)).resize((im.shape[1] // 2, im.shape[0] // 2), Image.LANCZOS).save(f'{OUT}/mat-{name}.png', compress_level=4)
    # the screen: everything inside the bezel's opening, as it is
    Image.fromarray((im[int(108 * S):int(604 * S), int(4 * S):int(828 * S)] * 255 + .5).astype(np.uint8)).save(f'{OUT}/screen-{name}.png')


for f, n in (('e-line-window.png', 'line'), ('e-brush-window.png', 'brush'), ('e-final-window.png', 'final'), ('e-grid-window.png', 'grid')):
    if len(sys.argv) < 3 or n in sys.argv[2:]: window(f, n)
# Density's value at each step of the knob
steps = json.load(open(f'{T}/e-density-steps.json')); ax, ay, aw, ah = steps['area']; os.makedirs(f'{OUT}/density', exist_ok=True)
for i in range(len(steps['steps'])):
    d = np.asarray(Image.open(f'{T}/e-density/{i:03d}.png').convert('RGB')); s = d.shape[1] / aw
    c = d[int((688 - ay) * s):int((706 - ay) * s), int((24 - ax) * s):int((100 - ax) * s)].astype(np.float32) / 255
    m = ss(.30, .5, c.max(2))[..., None]
    Image.fromarray((c * m * 255 + .5).astype(np.uint8)).save(f'{OUT}/density/{i:03d}.png')
json.dump(steps, open(f'{OUT}/density/steps.json', 'w'))
