"""The third Meta ad: a tiger in "Rising Forest". The plug-ins really used in whole windows, and shots of them as 3D objects with their real pictures on the screen.
    python3 edit.py <takes> <plates> <out.mp4 | out dir> [--frames 0-1879] [--stills 0,60] [--no-words] [--small .5] [--step 1]"""
import argparse, importlib.util, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = HERE + '/../../'; sys.path[:0] = [HERE + '/../v3', HERE + '/..', R + 'demo', R + 'hero/tools']
import cv2, numpy as np
import comp, edit_h as e
q = importlib.util.spec_from_file_location('v3edit', HERE + '/../v3/edit.py'); v3 = importlib.util.module_from_spec(q); q.loader.exec_module(v3)
from film3d import Three
W, H, BEAT = 1080, 1920, 30 * 60 / 124
SONG = 464                                                             # the song's picture that is the ad's first; its drop (beat 32) comes half a picture later
P = lambda b: round(b * BEAT + .52)                                    # the picture a beat of the ad falls on
USE, CLAWS, DENS, CONT, TEXT, LEVEL, CUT, CUTS, MODES, DEPTH, LOGO, NAME = (P(b) for b in (8, 20, 32, 40, 48, 58, 64, 72, 84, 100, 108, 114)); END, FRAMES = NAME + 53, P(129.5)
ROW, FX = v3.ROW, v3.FX
THREE = {'x-open': (0, 't-open', FX), 'x-dens': (DENS, 't-density', 0), 'x-level': (LEVEL, 't-level', 0), 'x-cut': (CUT, 't-cut', FX), 'x-depth': (DEPTH, 't-depth', FX), 'x-logo': (LOGO, 't-logo', 0)}
LATER = {'t-modes': 58, 't-depth': 58}                                 # filmed on the song one bar later (song-bar.wav): four beats are 58.06 pictures
DRAW, STENCIL = 1250, P(130 - 36)                            # where the modes are clicked


class Words(v3.Words):
    def __init__(s):
        t = comp.T; comp.T = 288; w = lambda rows, k=94, d=104: comp.words(rows, k, d); l = lambda rows, k=88, d=98: comp.lit(rows, k, d)
        s.all = [(0, USE - 1, w(('We hid a tiger', 'in this drop')), 'cut'), (USE, CLAWS - 1, l(('ArtFreq adds images', 'to your song')), 'play'), (CLAWS + 3, DENS - 1, l(('You can also draw',)), 'play'), (DENS, CONT - 1, l(('Density',)), 'play'),
                 (CONT, TEXT - 1, l(('Contrast',)), 'play'), (TEXT, LEVEL - 1, l(('It does text too',)), 'play'), (LEVEL, CUT - 1, l(('Level',)), 'play'), (P(66), MODES - 1, l(('ArtFreq FX cuts it', 'out of the song')), 'play'), (MODES, DRAW - 1, l(('Carve',)), 'play'),
                 (DRAW, STENCIL - 1, l(('Carve + Draw',)), 'play'), (STENCIL, DEPTH - 1, l(('Stencil',)), 'play'), (DEPTH, LOGO - 1, l(('Depth',)), 'play')]
        comp.T = t; s.card = s.end(1226)

    def over(s, a, f):
        if f >= NAME: k = s.card * float(np.clip((f - END + 3) / 8, 0, 1)); return a * (1 - k[..., 3:]) + k[..., :3]
        return s.captions(a, f, s.all)


class Film(e.Film):
    # how close the eye is to a window: (picture, times larger than the whole window, the place across it that stays in the middle), ...
    CAM = {'t-image': ((USE, 1, .5), (P(18.7), 1, .5), (P(19.8), 1.3, .36)), 't-claws': ((CLAWS, 1.3, .36), (DENS, 1.3, .36)),
           't-contrast': ((CONT, 1.16, .36), (TEXT, 1.16, .36)), 't-text': ((TEXT, 1.16, .36), (P(48.2), 1.16, .36), (P(49.2), 1, .5), (P(56), 1, .5), (P(57.2), 1.3, .36)), 't-cuts': ((CUTS, 1, .5), (MODES, 1, .5)), 't-modes': ((MODES, 1, .5), (DEPTH, 1, .5))}

    def __init__(s, takes, plates, words=True):
        super().__init__(takes, 'tag', False); s.words = Words() if words else None; s.solid = Three(plates)
        im = cv2.imread(HERE + '/tiger.png'); s.thumb = cv2.resize(im, (150, round(150 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        if words:
            for take, box, x in (('t-logo', (14, 8, 145, 42), 66), ('t-name', (8, 6, 149, 38), 548)): s.name(take, box, x)

    def name(s, take, box, x): n = v3.LOGO; v3.LOGO = LOGO; v3.Film.name(s, s.words.card, take, box, x); v3.LOGO = n

    def take(s, n):
        new = n not in s.open_; t = super().take(n)
        if new: t.zero += SONG - 320 + LATER.get(n, 0)                  # edit_h reads every take 320 pictures into the song
        return t

    def shot(s, f):
        g = s.ground.copy(); see = lambda n, late=0: s.view(g, s.take(n), f - late, s.CAM[n], f - late)
        three = lambda d: (lambda at, take, late: s.solid.frame(d, f - at, s.take(take).picture(f - late)[0], f))(*THREE[d])
        for end, d in ((USE, 'x-open'), (CLAWS, 't-image'), (DENS, 't-claws'), (CONT, 'x-dens'), (TEXT, 't-contrast'), (LEVEL, 't-text'), (CUT, 'x-level'), (CUTS, 'x-cut'), (MODES, 't-cuts'), (DEPTH, 't-modes'), (LOGO, 'x-depth'), (NAME, 'x-logo')):
            if f < end: return three(d) if d[0] == 'x' else see(d, FX if d in ('t-cuts', 't-modes') else 0)
        a, b = s.take('t-logo'), s.take('t-name'); k = float(np.clip((f - END + 5) / 9, 0, 1)); i = min(f - NAME, 53)                    # the 3D plug-ins stop where the real windows are, and become them
        flat = s.win(s.win(g, s.take('t-card'), f, 66, ROW, 466, False), b, f - FX, 548, ROW, 466, False) if k else 0
        if k == 1: return flat
        im = s.solid.pair(('endl', i, a.picture(f)[0]), ('endr', i, b.picture(f - FX)[0]), f); im = cv2.warpAffine(im, np.float32([[1, 0, 0], [0, 1, ROW - 762]]), (W, H), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT)
        return flat * k + (1 - k) * im


if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(k) for k in ('takes', 'plates', 'out')]; p.add_argument('--frames', default=f'0-{FRAMES - 1}'); p.add_argument('--stills'); p.add_argument('--no-words', action='store_true'); p.add_argument('--crf', default='8'); p.add_argument('--small', type=float, default=1.); p.add_argument('--step', type=int, default=1); p.add_argument('--times', action='store_true'); a = p.parse_args()
    if a.times: print({k: globals()[k] for k in 'USE CLAWS DENS CONT TEXT LEVEL CUT CUTS MODES DRAW STENCIL DEPTH LOGO NAME END FRAMES'.split()}); sys.exit()
    s = Film(a.takes, a.plates, not a.no_words); cv2.setNumThreads(2); w, h = round(W * a.small / 2) * 2, round(H * a.small / 2) * 2; size = lambda im: im if a.small == 1 else cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
    if a.stills: os.makedirs(a.out, exist_ok=True); [cv2.imwrite(f'{a.out}/{f:04d}.png', size(s.frame(f))[..., ::-1]) for f in map(int, a.stills.split(','))]; sys.exit()
    b, z = map(int, a.frames.split('-'))
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(30 / a.step), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', a.crf, '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709', a.out], stdin=subprocess.PIPE)
    for f in range(b, z + 1, a.step): ff.stdin.write(np.ascontiguousarray(size(s.frame(f))).tobytes())
    ff.stdin.close(); sys.exit(ff.wait())
