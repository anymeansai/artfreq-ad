"""What lies on the glass sheets while the window is apart: a hand (the picture ArtFreq plays at the
drop) and a word, in the canvas's own colours and drawn with its lines.

    python3 sheet_tex.py <pictures>/f0218.png"""
import os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
A = os.path.dirname(os.path.abspath(__file__)) + '/../assets'; W, H = 1910, 1155
C = np.array([[int(c[i:i + 2], 16) for i in (0, 2, 4)] for c in ('000000', '1b1036', '3d1466', '7a1f7f', 'b83a6e', 'e8664a', 'f9a13a', 'fce7a0', 'ffffff')], np.float32)


def save(name, v, lines):
    y = (np.arange(H) + .5) / H * lines; v = v * (.42 + .58 * np.cos(np.pi * (y % 1 - .5)) ** 2)[:, None]      # its lines
    x = np.clip(v, 0, 1) * (len(C) - 1); i = np.minimum(x.astype(int), len(C) - 2); f = (x - i)[..., None]
    Image.fromarray((C[i] * (1 - f) + C[i + 1] * f + .5).astype(np.uint8)).save(f'{A}/tex/sheet-{name}.png', compress_level=6)


h = cv2.imread(sys.argv[1], 0).astype(np.float32) / 255; h[:, :int(h.shape[1] * .246)] = 0; ys, xs = np.nonzero(h > .1); k = 1.32 * W / h.shape[1]
M = np.float32([[k, 0, W * .50 - k * (xs.min() + xs.max()) / 2], [0, k, H * .52 - k * (ys.min() + ys.max()) / 2]]); save('hand', np.clip(cv2.warpAffine(h, M, (W, H), flags=cv2.INTER_CUBIC), 0, 1) * 1.02, 96)
im = Image.new('L', (W, H)); f = ImageFont.truetype(f'{A}/fonts/SpaceGrotesk-SemiBold.ttf', 400); ImageDraw.Draw(im).text((W / 2, H / 2), 'ArtFreq', font=f, fill=255, anchor='mm'); save('word', np.asarray(im, np.float32) / 255 * .80, 96)
