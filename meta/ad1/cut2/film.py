"""Ad 1, the second cut: the real window, flat and large; one 3D shot, two seconds long.
    python3 film.py <takes> <plates of the logo shot> <out.mp4 | out dir> [--frames a-b] [--stills a,b] [--small .5]"""
import argparse, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/..')
import cv2, numpy as np
import film as one
from film import comp, e, Cuts, W, H
FIRST = 166                                                        # picture of the song (130 BPM) that is the ad's first: beat 12, four before the drop
fr = lambda beat: round(beat * 1800 / 130) - FIRST
TYPE, LIVE, DROP, MARK, END, FRAMES = (fr(b) for b in (20, 24, 33, 36, 40, 51))
#        from   take      points of the window in the middle of the picture, times larger, where its top row is; at the start and at the end
FLAT = [(0,     'b-hook', (434, 78, 1.50), (434, 78, 1.58)), (fr(16), 'b-hook', (434, 78, 1.85), (434, 78, 1.98)), (TYPE, 'b-type', (560, 0, .93), (560, 0, .93)),
        (LIVE,  'b-type', (415, 0, 1.30), (415, 0, 1.30)), (DROP, 'b-logo', (415, 0, 1.30), (415, 0, 1.30)), (MARK, '', 0, 0)]
WORDS = [(0, TYPE - 1, ('this is what a', 'smiley face sounds like')), (LIVE, DROP - 1, ('you can see it', 'in a spectrogram')), (MARK, END - 1, ('text, drawings,', 'images.'))]
TOP = 566


class Film:
    def __init__(s, takes, plates):
        s.d = takes; s.t = {}; s.press = 0.; s.curs = {}; s.b = one.Film(takes, plates, words=False); s.thumb = s.b.thumb; one.ZERO = FIRST + MARK - 360          # the 3D shot's plates are the first cut's pictures 360 and on
        c = Cuts(takes, 'b-logo'); c.zero = one.ZERO; s.b.t['a-logo'] = c; comp.L = 66; comp.T = 290; s.words = [(a, b, comp.words(r, 86, 96)) for a, b, r in WORDS]; s.card = e.Words.end(); s.fl = e.Film.__new__(e.Film); s.fl.press = 0.; s.fl.curs = {}

    def take(s, n):
        if n not in s.t: s.t[n] = Cuts(s.d, n); s.t[n].zero = FIRST
        return s.t[n]

    def flat(s, f):
        i = max(k for k, v in enumerate(FLAT) if v[0] <= f); a, n, p, q = FLAT[i]; t = (f - a) / (FLAT[i + 1][0] - a); cx, y0, z = (u + (v - u) * t for u, v in zip(p, q)); k = s.take(n); im, pt = k.picture(LIVE if n == 'b-type' and LIVE < f < LIVE + 10 else f); pt = k.p.get(f + FIRST, pt); S = k.scale          # for nine pictures Live is still empty
        out = np.full((H, W, 3), .035, np.float32) * np.float32([1, 1, 1.05]); w, h = im.shape[1] / S * z, (im.shape[0] / S - y0) * z; x0 = 540 - cx * z
        big = cv2.warpAffine(im if z > S / 1.5 else cv2.GaussianBlur(im, (0, 0), .35 * S / z), np.float32([[z / S, 0, x0], [0, z / S, TOP - y0 * z]]), (W, H), flags=cv2.INTER_LINEAR, borderValue=(9, 9, 9)).astype(np.float32) / 255
        out[TOP:min(H, int(TOP + h))] = big[TOP:min(H, int(TOP + h))]
        if n != 'b-hook' and pt and pt[3] != 'none':
            x, y = x0 + pt[0] * z, TOP + (pt[1] - y0) * z
            for age in range(10):
                g, r = k.p.get(f + FIRST - age), k.p.get(f + FIRST - age - 1)
                if g and r and g[2] and not r[2] and g[3] not in ('none', 'file'): e.Film.ring(out, x, y, age); break
            if y < H - 60: e.Film.cursor(s, out, x, y, pt[2], pt[3], 2.1)
        return out

    def frame(s, f):
        if f >= END:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); v = .050 + .026 * np.exp(-((yy - 700) / 620) ** 2 - ((xx - 540) / 700) ** 2); a = v[..., None] * np.float32([.98, .98, 1.04]); a = s.fl.win(a, s.take('b-end'), f, 66, 762, 466, False); a = s.fl.win(a, s.take('b-cut'), f - 3, 548, 762, 466, False)
        elif f >= MARK: a = s.b.frame(f - MARK + 360).astype(np.float32) / 255
        else: a = s.flat(f)
        for b, z, k in s.words + [(END, FRAMES, s.card)]:
            if b <= f <= z: a = a * (1 - k[..., 3:]) + k[..., :3]
        return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(k) for k in ('takes', 'plates', 'out')]; p.add_argument('--frames', default=f'0-{FRAMES - 1}'); p.add_argument('--stills'); p.add_argument('--small', type=float, default=1); a = p.parse_args(); s = Film(a.takes, a.plates); cv2.setNumThreads(2)
    if a.stills:
        os.makedirs(a.out, exist_ok=True); [cv2.imwrite(f'{a.out}/{f:04d}.png', s.frame(f)[..., ::-1]) for f in map(int, a.stills.split(','))]; sys.exit()
    b, z = map(int, a.frames.split('-')); w, h = round(W * a.small / 2) * 2, round(H * a.small / 2) * 2
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '8', '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709', a.out], stdin=subprocess.PIPE)
    for f in range(b, z + 1): im = s.frame(f); ff.stdin.write((im if a.small == 1 else cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)).tobytes())
    ff.stdin.close(); sys.exit(ff.wait())
