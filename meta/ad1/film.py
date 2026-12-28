"""Ad 1: the plug-in's real pictures on the 3D window, the pointer, the words, the end card.

    python3 film.py <takes dir> <plates dir> <out.mp4 | out dir> [--frames 0-580] [--stills 0,60] [--small .5] [--step 1]

Everything lit in the window is the recording; Blender only made the metal around it (plate.py)."""
import argparse, json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/..', HERE + '/../../demo', HERE + '/../../hero/tools', HERE]
import comp, edit_h as e
from look import read_exr, grade
from cam import CAM, keys, shot
W, H = 1080, 1920; FRAMES, SMILE, LOGO, MARK, END = 581, 236, 319, 360, 443; ZERO = 221          # picture 221 of the prepared song (130 BPM) is the ad's first, half a picture before beat 16
POWER = 1.45                                                       # how bright the canvas is
WORDS = [(111, SMILE - 1, ('you can see it', 'in a spectrogram')), (MARK, END - 1, ('text, drawings,', 'images.'))]
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


class Cuts(e.Cuts):
    def __init__(s, d, n): super().__init__(d, n); s.zero = ZERO


def lit(im):
    """which parts of the window give light: text, icons, lamps (as hero/tools/prep_tex.py); the knobs are Blender's"""
    f = im.astype(np.float32) / 255; mx, mn = f.max(2), f.min(2); sat = (mx - mn) / np.maximum(mx, 1e-3); k = np.clip(ss(.30, .50, mx) + ss(.45, .7, sat) * ss(.18, .4, mx), 0, 1); S = im.shape[1] / 1120
    for cx in (62, 142, 222): cv2.circle(k, (round(cx * S), round(661.5 * S)), round(25.5 * S), 0, -1)
    return f, k


TO_LIN = (np.arange(256, dtype=np.float32) / 255) ** 2.2
def light_of(im):
    """the same, quickly: the picture in linear light, and how much of it is lit"""
    lin = cv2.LUT(im, TO_LIN); mx = cv2.max(cv2.max(im[..., 0], im[..., 1]), im[..., 2]); mn = cv2.min(cv2.min(im[..., 0], im[..., 1]), im[..., 2]); on = TABLE[mx, mn]; S = im.shape[1] / 1120
    for cx in (62, 142, 222): cv2.circle(on, (round(cx * S), round(661.5 * S)), round(25.5 * S), 0, -1)
    return lin, on
TABLE = (lambda a: (lambda mx, sat: np.clip(ss(.30, .50, mx) + ss(.45, .7, sat) * ss(.18, .4, mx), 0, 1).astype(np.float32))(a[:, None], np.clip(a[:, None] - a[None], 0, 1) / np.maximum(a[:, None], 1e-3)))(np.arange(256) / 255)


class Film:
    def __init__(s, takes, plates, words=True):
        s.takes, s.plates, s.t, s.pl = takes, plates, {}, {}; s.press = 0.; s.curs = {}
        im = cv2.imread(HERE + '/../../hero/assets/img/anymeans-mark.png', cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; im = cv2.resize(im, (170, 136), interpolation=cv2.INTER_AREA); s.thumb = (im[..., :3] * im[..., 3:] + .07 * (1 - im[..., 3:]))[..., ::-1]
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); s.ground = (.0035 + .0075 * np.exp(-((y - 800) / 620) ** 2 - ((x - 540) / 640) ** 2))[..., None] * np.float32([.97, .98, 1.06])
        comp.L = 66; comp.T = 290; s.words = [(a, b, comp.words(r, 92, 102)) for a, b, r in WORDS] if words else []; s.card = e.Words.end() if words else None; s.flat = None

    def take(s, n): return s.t.setdefault(n, None) or s.t.__setitem__(n, Cuts(s.takes, n)) or s.t[n]

    def read(s, kind, d, f):
        if (kind, d, f) not in s.pl:
            for old in [k for k in s.pl if k[0] == kind][:-4]: del s.pl[old]
            p = f'{s.plates}/{d}/{f:04d}'; s.pl[kind, d, f] = np.array(json.load(open(p + '.json'))) if kind == 'cam' else read_exr(f'{p}-{"uv" if kind == "map" else "base"}.exr')
            if kind == 'map' and s.pl[kind, d, f].shape[0] != 2 * H: s.pl[kind, d, f] = cv2.resize(s.pl[kind, d, f], (2 * W, 2 * H), interpolation=cv2.INTER_NEAREST)      # a small trial render
        return s.pl[kind, d, f]

    def shot(s, f):
        """take, plates"""
        if f < SMILE: return 'a-type', 'type'
        return ('a-smile', 'smile') if f < LOGO else ('a-logo', 'logo' if f >= s.drop() else 'smile')

    @staticmethod
    def see(M, u, w=W, h=H):
        """where the points of the map u are in the picture of camera M, and how far away"""
        x, y, z = u[..., 0] * 11.2 - 5.6, u[..., 1] * 7.2 - 3.6, u[..., 2] - np.round(u[..., 2] / 5) * 5; v = [(M[i, 0] * x + M[i, 1] * y + M[i, 2] * z + M[i, 3]).astype(np.float32) for i in (0, 1, 3)]
        return (v[0] / v[2] * .5 + .5) * w - .5, (.5 - v[1] / v[2] * .5) * h - .5, v[2]

    def metal(s, d, f, u):
        """The metal of picture f: rendered, or put together from the rendered pictures before and after it, every point moved to where it is now."""
        K = [k for k in keys() if shot(k)[0] == shot(f)[0] and os.path.exists(f'{s.plates}/{d}/{k:04d}-base.exr')]; a, b = max([k for k in K if k <= f] or K[:1]), min([k for k in K if k >= f] or K[-1:]); out = 0; tot = max(1, b - a)
        for k, w in ((a, (b - f) / tot), (b, (f - a) / tot)) if a != b else ((a, 1.),):
            if w <= 0: continue
            x, y, _ = s.see(s.read('cam', d, k), u); im = s.read('base', d, k); q = im.shape[0] / H; out = out + min(1., w) * cv2.remap(im, (x + .5) * q - .5, (y + .5) * q - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        out *= (u[..., 2] > 1)[..., None]; return out

    def drop(s):
        p = s.take('a-logo').p; return min(n for n in p if p[n][3] != 'file' and n - 1 in p and p[n - 1][3] == 'file') - ZERO

    def frame(s, f):
        if f >= END: return s.over(s.end(f), f)
        n, d = s.shot(f); im, p = s.take(n).picture(116 if n == 'a-type' and 117 <= f <= 121 else f); p = s.take(n).p.get(f + ZERO, p)          # for five pictures Live is still empty
        u = s.read('map', d, f); M = s.read('cam', d, f); S = im.shape[1] / 1120; rows = np.flatnonzero(u[:, ::8, 2].max(1) > 1); r0, r1 = rows[0] // 2 * 2, rows[-1] // 2 * 2 + 2; u = u[r0:r1]; k = u[..., 2]          # only the rows the window is in
        lin, on = light_of(im); x, y = u[..., 0] * np.float32(1120 * S) - .5, (1 - u[..., 1]) * np.float32(720 * S) - .5; q = cv2.remap(lin, x, y, cv2.INTER_LINEAR); o = cv2.remap(on, x, y, cv2.INTER_LINEAR)
        gl = o * np.clip((k - np.float32(5.3)) / np.float32(4.4), 0, 1) * (k < 13); np.copyto(gl, np.float32(POWER), where=(k > 17) & (k < 23)); q *= gl[..., None]
        small = lambda v: cv2.copyMakeBorder(cv2.resize(v, (W, len(k) // 2), interpolation=cv2.INTER_AREA), r0 // 2, H - r1 // 2, 0, 0, cv2.BORDER_CONSTANT); light = small(q); stop = shot(f)[10]; u1 = np.zeros((H, W, 3), np.float32); u1[r0 // 2:r1 // 2] = u[::2, ::2]; px, py, far = s.see(M, u1); solid = u1[..., 2] > 1; far = np.where(solid, far, 0)
        if stop:                                                       # the same lens as the render's: what is nearer or farther than its focus goes soft
            c0, c1 = np.array(CAM(f)[0]), np.array(CAM(f)[1]); near = float(np.linalg.norm(c1 - c0)); mm = CAM(f)[2] / 1000; r = mm * mm / stop * np.abs(far - near) / np.maximum(far * (near - mm), .1) / .036 * H / 2 * solid; r = cv2.GaussianBlur(r.astype(np.float32), (0, 0), 6)
            levels = [0, 1.5, 3, 6, 12]; stack = [light] + [cv2.GaussianBlur(light, (0, 0), v / 1.9) for v in levels[1:]]; out = np.zeros_like(light); i = np.interp(r, levels, range(5))
            for j, v in enumerate(stack): out += v * np.clip(1 - np.abs(i - j), 0, 1)[..., None].astype(np.float32)
            light = out
        a = small(s.metal(d, f, u)) + light + s.ground * (1 - small((k > 1).astype(np.float32)))[..., None]
        v = [s.plates + f'/{d}/{q:04d}.json' for q in (f - 1, f + 1)]; v = [q if os.path.exists(q) and shot(j)[0] == shot(f)[0] else None for q, j in zip(v, (f - 1, f + 1))]
        if any(v):                                                     # half a picture's exposure, along the way every point moves
            A, B = (np.array(json.load(open(q))) if q else M for q in v); n_ = sum(q is not None for q in v); X0, Y0, _ = s.see(A, u1); X1, Y1, _ = s.see(B, u1); dx, dy = (np.where(solid, g, 0).astype(np.float32) / n_ * .5 for g in (X1 - X0, Y1 - Y0))
            if max(np.percentile(np.abs(dx), 99), np.percentile(np.abs(dy), 99)) > .8:
                yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); a = sum(cv2.remap(a.astype(np.float32), xx + dx * t, yy + dy * t, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for t in (-.4, -.2, 0, .2, .4)) / 5
        a = grade(a, f, bloom_amount=.05, vignette=.12, ca=0, grain=.008).astype(np.float32)
        if p and f > 110: s.pointer(a, M, p, f, s.take(n))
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
