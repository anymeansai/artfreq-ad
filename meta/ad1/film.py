"""Ad 1: the plug-in's real pictures on the 3D window, the pointer, the words, the end card.

    python3 film.py <takes dir> <plates dir> <out.mp4 | out dir> [--frames 0-580] [--stills 0,60] [--small .5] [--step 1]

Everything lit in the window is the recording; Blender only made the metal around it (plate.py)."""
import argparse, json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/..', HERE + '/../../demo', HERE + '/../../hero/tools', HERE]
import comp, edit_h as e
from look import read_exr, grade
from cam import PULL
W, H = 1080, 1920; FRAMES, SMILE, LOGO, END = 581, 222, 319, 443; ZERO = 221          # picture 221 of the prepared song (130 BPM) is the ad's first, half a picture before beat 16
POWER = 1.45                                                       # how bright the canvas is
WORDS = [(111, 221, ('you can see it', 'in a spectrogram')), (LOGO + 34, END - 1, ('text, drawings,', 'images.'))]
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


class Cuts(e.Cuts):
    def __init__(s, d, n): super().__init__(d, n); s.zero = ZERO


def lit(im):
    """which parts of the window give light: text, icons, lamps (as hero/tools/prep_tex.py); the knobs are Blender's"""
    f = im.astype(np.float32) / 255; mx, mn = f.max(2), f.min(2); sat = (mx - mn) / np.maximum(mx, 1e-3); k = np.clip(ss(.30, .50, mx) + ss(.45, .7, sat) * ss(.18, .4, mx), 0, 1); S = im.shape[1] / 1120
    for cx in (62, 142, 222): cv2.circle(k, (round(cx * S), round(661.5 * S)), round(25.5 * S), 0, -1)
    return f, k


class Film:
    def __init__(s, takes, plates, words=True):
        s.takes, s.plates, s.t, s.pl = takes, plates, {}, {}; s.press = 0.; s.curs = {}
        im = cv2.imread(HERE + '/../../hero/assets/img/anymeans-mark.png', cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; im = cv2.resize(im, (170, 136), interpolation=cv2.INTER_AREA); s.thumb = (im[..., :3] * im[..., 3:] + .07 * (1 - im[..., 3:]))[..., ::-1]
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); s.ground = (.0035 + .0075 * np.exp(-((y - 800) / 620) ** 2 - ((x - 540) / 640) ** 2))[..., None] * np.float32([.97, .98, 1.06])
        comp.L = 66; comp.T = 290; s.words = [(a, b, comp.words(r, 92, 102)) for a, b, r in WORDS] if words else []; s.card = e.Words.end() if words else None; s.flat = None

    def take(s, n): return s.t.setdefault(n, None) or s.t.__setitem__(n, Cuts(s.takes, n)) or s.t[n]

    def plate(s, d, f):
        if (d, f) not in s.pl:
            if len(s.pl) > 5: s.pl.clear()
            b = read_exr(f'{s.plates}/{d}/{f:04d}-base.exr'); u = read_exr(f'{s.plates}/{d}/{f:04d}-uv.exr'); b = b if b.shape[0] == H else cv2.resize(b, (W, H), interpolation=cv2.INTER_CUBIC); u = u if u.shape[0] == 2 * H else cv2.resize(u, (2 * W, 2 * H), interpolation=cv2.INTER_NEAREST)
            s.pl[d, f] = b, u, np.array(json.load(open(f'{s.plates}/{d}/{f:04d}.json')))
        return s.pl[d, f]

    def shot(s, f):
        """take, plates, the plate's picture"""
        if f < SMILE: return 'a-type', 'type', f if PULL[0] < f < PULL[1] else PULL[f >= PULL[1]]
        if f < LOGO: return 'a-smile', 'smile', 230
        k = s.take('a-logo'); return 'a-logo', 'logo' if f >= s.drop() else 'smile', 230

    def drop(s):
        p = s.take('a-logo').p; return min(n for n in p if p[n][3] != 'file' and n - 1 in p and p[n - 1][3] == 'file') - ZERO

    def frame(s, f):
        if f >= END: return s.over(s.end(f), f)
        n, d, k = s.shot(f); im, p = s.take(n).picture(f); base, u, M = s.plate(d, k); p = s.take(n).p.get(f + ZERO, p); S = im.shape[1] / 1120; S0 = np.linalg.norm(M[:3, 0]); f_, on = lit(im)
        screen = u[..., 2] > 150; screen &= u[..., 2] < 250; panel = (u[..., 2] > 10) & (u[..., 2] < 150); gl = np.where(panel, (u[..., 2] - 50) / 50, 0)
        # the model's textures: the whole window on the metal, the canvas's rectangle on the screen
        x = np.where(screen, 4 + u[..., 0] * 824, u[..., 0] * 1120) * S - .5; y = np.where(screen, 108 + (1 - u[..., 1]) * 496, (1 - u[..., 1]) * 720) * S - .5
        lin = f_ ** 2.2; m = cv2.remap(lin * on[..., None], x.astype(np.float32), y.astype(np.float32), cv2.INTER_LINEAR) * gl[..., None].astype(np.float32); q = cv2.remap(lin, x.astype(np.float32), y.astype(np.float32), cv2.INTER_LINEAR) * (screen * POWER)[..., None].astype(np.float32)
        a = base + cv2.resize(m + q, (W, H), interpolation=cv2.INTER_AREA) + s.ground * cv2.resize((u[..., 2] < 1).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)[..., None]
        a = grade(a, f, bloom_amount=.05, vignette=.12, ca=0, grain=.008).astype(np.float32)
        if p and f > 70: s.pointer(a, M, p, f, s.take(n))
        return s.over(a, f)

    def at(s, M, x, y): v = M @ np.array([(x - 560) / 100, (360 - y) / 100, 0, 1]); return (v[0] / v[3] * .5 + .5) * W, (.5 - v[1] / v[3] * .5) * H

    def pointer(s, a, M, p, f, t):
        px, py, down, kind = p
        if kind == 'none' or py > 1000: return
        x, y = s.at(M, px, py)
        for age in range(10):
            q, r = t.p.get(f + ZERO - age), t.p.get(f + ZERO - age - 1)
            if q and r and q[2] and not r[2] and q[3] not in ('none', 'file'): e.Film.ring(a, x, y, age); break
        e.Film.cursor(s, a, x, y, down, kind, 2.1)

    def end(s, f):
        if s.flat is None: s.flat = e.Film.__new__(e.Film); s.flat.press = 0.; s.flat.curs = {}
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); v = .050 + .026 * np.exp(-((yy - 700) / 620) ** 2 - ((xx - 540) / 700) ** 2); g = v[..., None] * np.float32([.98, .98, 1.04])
        a = e.Film.win(s.flat, g, s.take('a-end'), f, 66, 762, 466, False); return e.Film.win(s.flat, a, s.take('a-cut'), f - 3, 548, 762, 466, False)

    def over(s, a, f):
        for b, z, k in s.words:
            if b <= f <= z: a = a * (1 - k[..., 3:]) + k[..., :3]
        if f >= END and s.card is not None: a = a * (1 - s.card[..., 3:]) + s.card[..., :3]
        return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(k) for k in ('takes', 'plates', 'out')]; p.add_argument('--frames', default='0-580'); p.add_argument('--stills'); p.add_argument('--small', type=float, default=1); p.add_argument('--step', type=int, default=1); p.add_argument('--crf', default='6'); p.add_argument('--no-words', action='store_true'); a = p.parse_args()
    s = Film(a.takes, a.plates, not a.no_words); cv2.setNumThreads(2)
    if a.stills:
        os.makedirs(a.out, exist_ok=True)
        for f in map(int, a.stills.split(',')): cv2.imwrite(f'{a.out}/{f:04d}.png', s.frame(f)[..., ::-1])
        sys.exit()
    b, z = map(int, a.frames.split('-')); w, h = round(W * a.small / 2) * 2, round(H * a.small / 2) * 2
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(30 / a.step), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', a.crf, '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709', a.out], stdin=subprocess.PIPE)
    for f in range(b, z + 1, a.step): im = s.frame(f); ff.stdin.write((im if a.small == 1 else cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)).tobytes())
    ff.stdin.close(); sys.exit(ff.wait())
