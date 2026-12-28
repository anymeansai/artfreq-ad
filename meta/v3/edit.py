"""The two Meta ads on their first timeline: the plug-ins really used in whole windows, and shots of the plug-ins as 3D objects with their real pictures on the screen.
    python3 edit.py <takes> <plates> <out.mp4 | out dir> --ad tag|face [--frames 0-639] [--stills 0,60] [--no-words] [--small .5] [--step 1]"""
import argparse, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/..', HERE + '/../../demo', HERE + '/../../hero/tools']
import cv2, numpy as np
import comp, edit_h as e
from film3d import Three
W, H, BEAT = 1080, 1920, 40 / 3
USE, DROP, PICS, CUT, HOLES, BOTH, LOGO, NAME, END, FRAMES = 67, 160, 213, 320, 427, 480, 533, 587, 640, 747          # first pictures of the shots
ROW = 824                                                              # the top of the end card's two windows; their names stand over them
DIALS, DENSITY, LEVEL, DEPTH = 267, 320, 373, 427                       # the dials: beats 44 to 60 of the song once more, played between pictures 479 and 480 (--dials; its pictures are numbered as the song is)
FX = 3                                                                 # ArtFreq FX draws its playhead three pictures ahead of what is heard


class Words(e.Words):
    """White over the 3D opening, made with ArtFreq over the windows. The same words as in the first version."""
    def __init__(s, ad):
        t = comp.T; comp.T = 288; w = lambda rows, k=94, d=104: comp.words(rows, k, d); l = lambda rows, k=88, d=98: comp.lit(rows, k, d); tag = ad == 'tag'
        s.all = [(0, USE - 1, w(('We hid a producer tag', 'in this beat'), 86, 98) if tag else w(('We hid a face', 'in this beat')), 'cut'), (USE, DROP - 1, l(('ArtFreq adds it', 'to the beat')), 'play'),
                 (PICS + 3, CUT - 1, l(('It adds drawings', 'and images too') if tag else ('It adds text', 'and drawings too')), 'play'), (CUT + 3, HOLES - 1, l(('ArtFreq FX cuts it', 'out of the beat')), 'play')]
        s.dials = [(b, z, l((n,)), 'play') for b, z, n in ((DIALS, DENSITY - 1, 'Contrast'), (DENSITY, LEVEL - 1, 'Density'), (LEVEL, DEPTH - 1, 'Level'), (DEPTH, BOTH - 1, 'Depth'))]
        comp.T = t; s.card = s.end(1226); s.names = comp.layer(lambda d, im: [comp.text(d, (66, y), n, comp.font(64), track=-.02) for y, n in ((338, 'Add with ArtFreq'), (872, 'Cut out with ArtFreq FX'))]); s.shade = 0.

    def over(s, a, f):
        if f >= LOGO: k = s.card * float(np.clip((f - END + 3) / 8, 0, 1)); return a * (1 - k[..., 3:]) + k[..., :3]          # the words come in as the windows arrive
        if f >= BOTH: k = s.names; return a * (1 - k[..., 3:]) + k[..., :3]
        return s.captions(a, f, s.all)

    def captions(s, a, f, which):
        for b, z, k, how in which:
            if not b <= f <= z: continue
            if how == 'play' and f - b < 10: x = 66 + 1000 * (f - b + 1) / 10; k = k * np.clip((x - np.arange(W, dtype=np.float32)) / 24 + .5, 0, 1)[None, :, None]          # plays in from the left, as ArtFreq would
            a = a * (1 - k[..., 3:]) + k[..., :3]
        return a


class Film(e.Film):
    # how close the eye is to a window: (picture, times larger than the whole window, the place across it that stays in the middle), ...
    CAM = {'i-tag': ((USE, 1, .5), (124, 1, .5), (142, 1.2, .43)), 'j-face': ((USE, 1, .5), (124, 1, .5), (142, 1.2, .43)), 'j-pics': ((PICS, 1, .5), (238, 1, .5), (256, 1.2, .43)), 'i-cut': ((CUT, 1, .5), (END, 1, .5))}

    def __init__(s, takes, plates, ad, words=True):
        super().__init__(takes, ad, False); s.words = Words(ad) if words else None; s.solid = Three(plates)
        if words:
            for take, box, x in (('e-logo', (14, 8, 145, 42), 66), ('e-name', (8, 6, 149, 38), 548)): s.name(s.words.card, take, box, x)

    def name(s, card, take, box, x, h=52, y=754):
        """the plug-in's own name out of its header (box: points of the window), without the header's dark ground, laid on the end card"""
        t = s.take(take); im = t.picture(LOGO + 60)[0].astype(np.float32) / 255; x0, y0, x1, y1 = (round(v * t.scale) for v in box); im = im[y0:y1, x0:x1]; a = np.clip((im.max(2) - .20) / .45, 0, 1); ys, xs = np.nonzero(a > .5); im, a = (v[ys.min():ys.max() + 1, xs.min():xs.max() + 1] for v in (im, a))
        size = (round(im.shape[1] * h / im.shape[0]), h); k = cv2.resize(np.dstack([im * a[..., None], a]), size, interpolation=cv2.INTER_AREA); card[y:y + h, x:x + size[0]] = k

    def three(s, shot, take, f, late=0): i = f - {'open': 0, 'drop': DROP, 'dropt': DROP, 'holes': HOLES, 'logo': LOGO, 'dens': DENSITY, 'depth': DEPTH}[shot]; return s.solid.frame(shot, i, s.take(take).picture(f - late)[0], f)

    def dial(s, f):
        """One dial a bar, turned up: two in the window by hand, two in 3D from close by with a still camera"""
        flat = lambda n: s.win(s.ground.copy(), s.take(n), f, 20, 430, 1270)          # whole canvas and the dials under it, clear of what the apps lay over the lower part
        a = flat('k-contrast') if f < DENSITY else s.three('dens', 'k-density', f) if f < LEVEL else flat('k-level') if f < DEPTH else s.three('depth', 'k-depth', f, FX)
        return s.words.captions(a, f, s.words.dials) if s.words else a

    def shot(s, f):
        g = s.ground.copy(); tag = s.ad == 'tag'; held = lambda n: s.HOLD.get(n, {}).get(f, f); see = lambda n, late=0: s.view(g, s.take(n), f - late, s.CAM[n], held(n) - late)
        if f < USE: return s.three('open', 'o-tag', f, FX) if tag else s.three('open', 'o-face', f, FX)
        if f < DROP: return see('i-tag' if tag else 'j-face')
        if f < PICS: return s.three('drop', 'd-face', f) if tag else s.three('dropt', 'd-tag', f)
        if f < CUT: return see('j-pics')
        if f < HOLES: return see('i-cut', FX)
        if f < BOTH: return s.three('holes', 'c-tag', f, FX)
        if f < LOGO: a, b = s.take('j-play'), s.take('i-cut'); g = s.win(g, a, f, 66, 366, 690, False); return s.win(g, b, f - FX, 66, 900, 690, False)
        if f < NAME: return s.three('logo', 'e-logo', f)
        a, b = s.take('e-logo'), s.take('e-name'); k = float(np.clip((f - END + 5) / 9, 0, 1)); i = min(f - NAME, 53)                     # the 3D plug-ins stop where the real windows are, and become them
        flat = s.win(s.win(g, s.take('e-card'), f, 66, ROW, 466, False), b, f - FX, 548, ROW, 466, False) if k else 0
        if k == 1: return flat
        im = s.solid.pair(('endl', i, a.picture(f)[0]), ('endr', i, b.picture(f - FX)[0]), f); im = cv2.warpAffine(im, np.float32([[1, 0, 0], [0, 1, ROW - 762]]), (W, H), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT)          # cam.py's camera stops with the windows at 762: a lens shift
        return flat * k + (1 - k) * im


if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(k) for k in ('takes', 'plates', 'out')]; p.add_argument('--ad', default='tag', choices=('tag', 'face')); p.add_argument('--frames', default=f'0-{FRAMES - 1}'); p.add_argument('--stills'); p.add_argument('--no-words', action='store_true'); p.add_argument('--dials', action='store_true'); p.add_argument('--crf', default='8'); p.add_argument('--small', type=float, default=1.); p.add_argument('--step', type=int, default=1); a = p.parse_args()
    s = Film(a.takes, a.plates, a.ad, not a.no_words); cv2.setNumThreads(2)
    if a.dials: s.frame = lambda f: (np.clip(s.dial(f), 0, 1) * 255 + .5).astype(np.uint8)
    if a.stills: os.makedirs(a.out, exist_ok=True); [cv2.imwrite(f'{a.out}/{f:04d}.png', s.frame(f)[..., ::-1]) for f in map(int, a.stills.split(','))]; sys.exit()
    b, z = map(int, a.frames.split('-')); w, h = round(W * a.small / 2) * 2, round(H * a.small / 2) * 2
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(30 / a.step), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', a.crf, '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709', a.out], stdin=subprocess.PIPE)
    for f in range(b, z + 1, a.step): im = s.frame(f); ff.stdin.write((im if a.small == 1 else cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)).tobytes())
    ff.stdin.close(); sys.exit(ff.wait())
