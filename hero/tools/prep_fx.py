"""Ad F's pictures for the 3D windows, from the plug-ins' own windows (tools/adreel --takes f-ui,f-main --scale 8).
Nothing is redrawn: `emit` keeps the pixels that are lit, `mat` says what the metal is made of, `screen` is the canvas.
ArtFreq FX's window (720 x 440) sits in the middle of a 1120 x 720 sheet, so that both windows share one set of builders.
    python3 prep_fx.py <captures>"""
import os, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
T = sys.argv[1]; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'tex'); S = 8
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
SCREEN = {'fx': (6, 56, 700, 324), 'fxb': (40, 88, 632, 292), 'main': (4, 108, 824, 496)}      # what the screen plane shows, in points of its own window


def maps(im, name, knobs):
    mx, mn = im.max(2), im.min(2); sat = (mx - mn) / np.maximum(mx, 1e-3); lit = np.clip(ss(.30, .50, mx) + ss(.45, .7, sat) * ss(.18, .4, mx), 0, 1); well = 1 - ss(.036, .062, mx)
    h, w = mx.shape; pad = ((720 * S - h) // 2, (1120 * S - w) // 2)
    if knobs:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / S
        for cx in (62, 142, 222): k = 1 - ss(24.5, 26.5, np.hypot(xx - cx, yy - 661.5)); lit *= 1 - k; well *= 1 - k
        a = (slice(688 * S, 706 * S), slice(24 * S, 100 * S)); lit[a] = 0; well[a] = 0
    e = np.zeros((720 * S, 1120 * S, 3), np.uint8); q = (slice(pad[0], pad[0] + h), slice(pad[1], pad[1] + w)); e[q] = im * lit[..., None] * 255 + .5; Image.fromarray(e).save(f'{OUT}/emit-{name}.png', compress_level=4)
    m = np.zeros((720 * S, 1120 * S, 3), np.uint8); m[q] = np.stack([lit, well, 0 * lit], 2) * 255 + .5; Image.fromarray(m).resize((560 * S, 360 * S), Image.LANCZOS).save(f'{OUT}/mat-{name}.png', compress_level=4)


def one(a):
    file, name, kind, full = a; im = np.asarray(Image.open(f'{T}/{file}').convert('RGB')).astype(np.float32) / 255
    if name == 'fx-grid':                                              # the song just outside the pass leaks into its first and last moments: clean grid from next to it
        for x0, x1, s in ((46.2, 52, 8), (691, 697.8, -9)): im[62 * S:362 * S, int(x0 * S):int(x1 * S)] = im[62 * S:362 * S, int((x0 + s) * S):int((x0 + s) * S) + int(x1 * S) - int(x0 * S)]
    if full: maps(im, name, kind == 'main')
    x, y, w, h = SCREEN[kind]; Image.fromarray((im[y * S:(y + h) * S, x * S:(x + w) * S] * 255 + .5).astype(np.uint8)).save(f'{OUT}/screen-{name}.png', compress_level=4); return name


if __name__ == '__main__':
    with ProcessPoolExecutor(3) as ex:
        print(list(ex.map(one, [('f-ui-carve.png', 'fx-carve', 'fx', 1), ('f-ui-carveDraw.png', 'fx-draw', 'fxb', 1), ('f-ui-song.png', 'fx-song', 'fx', 0), ('f-ui-grid.png', 'fx-grid', 'fx', 0),
                                ('f-line-window.png', 'f-line', 'main', 1), ('f-face-window.png', 'f-face', 'main', 1), ('f-grid-window.png', 'f-grid', 'main', 0)])))
