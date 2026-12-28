"""The plug-in's real pictures on the 3D windows. Everything lit is the recording; Blender only made the metal round it (plate.py).
    Three(plates).frame(shot, picture of the shot, recorded picture, seed) -> the finished picture, 0 to 1"""
import json, os, sys
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../../hero/tools']
import cam as C
from look import read_exr, grade
W, H = 1080, 1920; POWER = 1.45
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
TO_LIN = (np.arange(256, dtype=np.float32) / 255) ** 2.2
TABLE = (lambda a: (lambda mx, sat: np.clip(ss(.30, .50, mx) + ss(.45, .7, sat) * ss(.18, .4, mx), 0, 1).astype(np.float32))(a[:, None], np.clip(a[:, None] - a[None], 0, 1) / np.maximum(a[:, None], 1e-3)))(np.arange(256) / 255)          # by brightest and darkest channel: does this part give light (text, icons, lamps)


class Three:
    def __init__(s, plates):
        s.plates, s.pl = plates, {}; y, x = np.mgrid[0:H, 0:W].astype(np.float32); s.ground = (.0035 + .0075 * np.exp(-((y - 860) / 640) ** 2 - ((x - 540) / 660) ** 2))[..., None] * np.float32([.97, .98, 1.06])

    def read(s, kind, d, f):
        if (kind, d, f) not in s.pl:
            for old in [k for k in s.pl if k[0] == kind][:-4]: del s.pl[old]
            p = f'{s.plates}/{d}/{f:04d}'; s.pl[kind, d, f] = np.array(json.load(open(p + '.json'))) if kind == 'cam' else read_exr(f'{p}-{"uv" if kind == "map" else "base"}.exr')
            if kind == 'map' and s.pl[kind, d, f].shape[0] != 2 * H: s.pl[kind, d, f] = cv2.resize(s.pl[kind, d, f], (2 * W, 2 * H), interpolation=cv2.INTER_NEAREST)
        return s.pl[kind, d, f]

    @staticmethod
    def see(M, u, size):
        """where the points of the map u are in the picture of camera M, and how far away"""
        x, y, z = (u[..., 0] - .5) * size[0], (u[..., 1] - .5) * size[1], u[..., 2] - np.round(u[..., 2] / 5) * 5; v = [(M[i, 0] * x + M[i, 1] * y + M[i, 2] * z + M[i, 3]).astype(np.float32) for i in (0, 1, 3)]
        return (v[0] / v[2] * .5 + .5) * W - .5, (.5 - v[1] / v[2] * .5) * H - .5, v[2]

    def metal(s, d, f, u, size):
        """the metal of picture f: rendered, or put together from the rendered pictures before and after it, every point moved to where it is now"""
        if 'still' in C.SHOTS[d]:                                      # one plate, and the dial that is turned
            im = s.read('base', d, 0); K = [int(n[:4]) for n in os.listdir(f'{s.plates}/{d}') if n.endswith('-dial.exr') and int(n[:4]) <= f]
            if K: v = read_exr(f'{s.plates}/{d}/{max(K):04d}-dial.exr'); im = np.where(v.max(2, keepdims=True) > 0, v, im)
            x, y, _ = s.see(s.read('cam', d, 0), u, size); q = im.shape[0] / H; return cv2.remap(im, (x + .5) * q - .5, (y + .5) * q - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * (u[..., 2] > 1)[..., None]
        K = sorted(int(n[:4]) for n in os.listdir(f'{s.plates}/{d}') if n.endswith('-base.exr')); a, b = max([k for k in K if k <= f] or K[:1]), min([k for k in K if k >= f] or K[-1:]); out = 0; tot = max(1, b - a)
        for k, w in ((a, (b - f) / tot), (b, (f - a) / tot)) if a != b else ((a, 1.),):
            if w <= 0: continue
            x, y, _ = s.see(s.read('cam', d, k), u, size); im = s.read('base', d, k); q = im.shape[0] / H; out = out + min(1., w) * cv2.remap(im, (x + .5) * q - .5, (y + .5) * q - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return out * (u[..., 2] > 1)[..., None]

    def frame(s, d, f, im, seed=0): return s.finish(s.lay(d, f, im), seed)

    def pair(s, a, b, seed=0):
        """two windows that stand side by side, seen by one camera: (shot, picture, recorded picture) each"""
        A, B = (s.lay(*v, ground=False) for v in (a, b)); return s.finish(A[..., :3] + B[..., :3] + s.ground * np.clip(1 - A[..., 3:] - B[..., 3:], 0, 1), seed)

    @staticmethod
    def finish(a, seed): return np.clip(grade(a, seed, bloom_amount=.06, vignette=.12, ca=0, grain=.008), 0, 1).astype(np.float32)

    def lay(s, d, f, im, ground=True):
        shot = C.SHOTS[d]; size = C.SIZE[shot['win']]; af = shot['win'] == 'af'; still = 'still' in shot; u = s.read('map', d, 0 if still else f); M = s.read('cam', d, 0 if still else f); h0, w0 = im.shape[:2]
        rows = np.flatnonzero(u[:, ::8, 2].max(1) > 1)
        if not len(rows): return np.zeros((H, W, 4), np.float32)          # not in the picture yet
        r0, r1 = rows[0] // 2 * 2, rows[-1] // 2 * 2 + 2; u = u[r0:r1]; k = u[..., 2]          # only the rows the window is in
        lin = cv2.LUT(im, TO_LIN); on = TABLE[im.max(2), im.min(2)]
        if af:
            for cx in (62, 142, 222): cv2.circle(on, (round(cx * w0 / 1120), round(661.5 * w0 / 1120)), round(25.5 * w0 / 1120), 0, -1)          # the knobs are Blender's
        x, y = u[..., 0] * np.float32(w0) - .5, (1 - u[..., 1]) * np.float32(h0) - .5; q = cv2.remap(lin, x, y, cv2.INTER_LINEAR); o = cv2.remap(on, x, y, cv2.INTER_LINEAR)
        gl = o * np.clip((k - np.float32(5.3)) / np.float32(4.4), 0, 1) * (k < 13); np.copyto(gl, np.float32(POWER), where=(k > 17) & (k < 23)); q *= gl[..., None]
        small = lambda v: cv2.copyMakeBorder(cv2.resize(v, (W, len(k) // 2), interpolation=cv2.INTER_AREA), r0 // 2, H - r1 // 2, 0, 0, cv2.BORDER_CONSTANT); light = small(q); u1 = np.zeros((H, W, 3), np.float32); u1[r0 // 2:r1 // 2] = u[::2, ::2]; far = s.see(M, u1, size)[2]; solid = u1[..., 2] > 1; far = np.where(solid, far, 0)
        pos, to, lens, _, stop = C.cam(d, f)
        if stop:                                                       # the same lens as the render's: what is nearer or farther than its focus goes soft
            near = float(np.linalg.norm(np.subtract(to, pos))); mm = lens / 1000; r = mm * mm / stop * np.abs(far - near) / np.maximum(far * (near - mm), .1) / .036 * H / 2 * solid; r = cv2.GaussianBlur(r.astype(np.float32), (0, 0), 6)
            levels = [0, 1.5, 3, 6, 12]; stack = [light] + [cv2.GaussianBlur(light, (0, 0), v / 1.9) for v in levels[1:]]; out = np.zeros_like(light); i = np.interp(r, levels, range(5))
            for j, v in enumerate(stack): out += v * np.clip(1 - np.abs(i - j), 0, 1)[..., None].astype(np.float32)
            light = out
        there = small((k > 1).astype(np.float32))[..., None]; a = small(s.metal(d, f, u, size)) + light; a = a + s.ground * (1 - there) if ground else np.concatenate([a, there], 2).astype(np.float32)
        v = [q if os.path.exists(f'{s.plates}/{d}/{q:04d}.json') else None for q in (f - 1, f + 1)]
        if not still and any(q is not None for q in v):                              # half a picture's exposure, along the way every point moves
            A, B = (s.read('cam', d, q) if q is not None else M for q in v); n = sum(q is not None for q in v); X0, Y0, _ = s.see(A, u1, size); X1, Y1, _ = s.see(B, u1, size); dx, dy = (np.where(solid, g, 0).astype(np.float32) / n * .5 for g in (X1 - X0, Y1 - Y0))
            if max(np.percentile(np.abs(dx), 99), np.percentile(np.abs(dy), 99)) > .8:
                yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); T = np.linspace(-.45, .45, 9, dtype=np.float32); a = a.astype(np.float32); a = sum(cv2.remap(a, xx + dx * t, yy + dy * t, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for t in T) / len(T)
        return a


if __name__ == '__main__':                                             # python3 film3d.py <takes> <plates> <out dir> <shot> <take> <late> <pictures 0,20,40>
    sys.path[:0] = [HERE + '/..', HERE + '/../../demo']; import edit_h
    takes, plates, out, d, take, late, ps = sys.argv[1:8]; os.makedirs(out, exist_ok=True); t = Three(plates); r = edit_h.Cuts(takes, take)
    for f in map(int, ps.split(',')): cv2.imwrite(f'{out}/{d}-{take}-{f:04d}.png', (t.frame(d, f, r.picture(C.SHOTS[d]['at'] + f - int(late))[0], f) * 255 + .5).astype(np.uint8)[..., ::-1])
