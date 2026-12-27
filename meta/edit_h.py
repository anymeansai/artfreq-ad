"""Puts the two Meta ads together: the 3D pictures (scene_h.py), the filmed windows (tools/adreel), the words.

    python3 edit_h.py <takes dir> <3D dir> <out.mp4> --ad tag|face [--frames 0-639] [--stills 0,60] [--no-words]

tag: opens on the producer tag, the face comes on the drop. face: the other way round. From ArtFreq FX to the end they are the same.
Nothing in a window is retouched: it is cut out, scaled and laid on a dark ground. Only the pointer is drawn, where the real one was."""
import argparse, os, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../demo', HERE + '/../hero/tools']
import comp, edit
from edit import Take, W, H, pointer
from look import read_exr, grade
comp.L = 66
FRAMES, BEAT = 640, 40 / 3
FLAT, WINDOW, TYPE, DROP, PICS, CUT, HOLES, BOTH, END = 60, 67, 87, 160, 213, 320, 427, 480, 533          # first pictures of the shots; from FLAT the plain is the plug-in's own picture


def ss(a, b, x): t = min(1., max(0., (x - a) / (b - a))); return t * t * (3 - 2 * t)


class Cuts(Take):
    """A take filmed in more than one stretch: which picture of the file is which picture of the ad."""
    def __init__(s, *a):
        super().__init__(*a); s.zero += 320; s.order = sorted(s.p); s.at, s.pipe = -2, None                  # the takes run on the song's clock, the ad starts 24 beats into it

    def picture(s, f):
        n = f + s.zero; i = max(0, int(np.searchsorted(s.order, n, 'right')) - 1)
        if s.pipe is None or i < s.at or i > s.at + 40:
            if s.pipe: s.pipe.kill()
            s.pipe = subprocess.Popen(['ffmpeg', '-v', 'fatal', '-ss', f'{max(0, i / 30 - .001)}', '-i', s.path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE); s.at = i - 1
        while s.at < i: s.now = np.frombuffer(s.pipe.stdout.read(s.w * s.h * 3), np.uint8).reshape(s.h, s.w, 3); s.at += 1
        return s.now, s.p.get(s.order[i])


class Words:
    """White over the 3D shots, made with ArtFreq over the windows."""
    def __init__(s, ad):
        t = comp.T; comp.T = 288; w = lambda rows, k=94, d=104: comp.words(rows, k, d); l = lambda rows, k=88, d=98: comp.lit(rows, k, d); tag = ad == 'tag'
        s.all = [(0, FLAT - 1, w(('We hid a producer tag', 'in this beat'), 86, 98) if tag else w(('We hid a face', 'in this beat')), 'cut'), (WINDOW + 4 * tag, DROP - 1, l(('ArtFreq adds it', 'to the beat')), 'play'),
                 (PICS + 3, CUT - 1, l(('It adds drawings', 'and images too') if tag else ('It adds text', 'and drawings too')), 'play'), (CUT + 3, HOLES - 1, l(('ArtFreq FX cuts it', 'out of the beat')), 'play')]
        k = comp.layer(lambda d, im: comp.text(d, (66, 1236), '3D render', comp.font(30, 'Medium'), fill=(255, 255, 255, 225))); dark = np.clip(cv2.GaussianBlur(k[..., 3], (0, 0), 9) * 2.6, 0, .6)[..., None]; s.tag = np.concatenate([k[..., :3], k[..., 3:] + dark * (1 - k[..., 3:])], 2)
        s.tags = [(0, FLAT - 1 if tag else WINDOW - 1), (DROP, PICS - 1), (HOLES, BOTH - 1)]; comp.T = t; s.card = s.end()
        s.names = comp.layer(lambda d, im: [comp.text(d, (66, y), n, comp.font(64), track=-.02) for y, n in ((338, 'Add with ArtFreq'), (832, 'Cut out with ArtFreq FX'))])
        s.shade = np.clip(cv2.GaussianBlur((s.all[0][2][..., 3] > .1).astype(np.float32), (0, 0), 38) * 1.5, 0, .62)[..., None] if not tag else 0.          # the face is behind the first words

    @staticmethod
    def end():
        def p(d, im):
            e = Image.open(f'{comp.A}/img/artfreq-emblem.png').convert('RGBA'); h = 140; e = e.resize((round(e.width * h / e.height), h), Image.LANCZOS); im.alpha_composite(e, (62, 286)); small = dict(fill=(255, 255, 255, 200), track=-.005)
            comp.text(d, (238, 397), 'ArtFreq', comp.font(120), track=-.03); comp.text(d, (66, 502), 'VST3 • AU', comp.font(54, 'Medium'), track=-.01); x = 66
            for n, h in (('apple', 50), ('windows', 42), ('linux', 50)):
                k = Image.open(f'{comp.A}/img/os-{n}.png').convert('RGBA'); k = k.crop(k.getbbox()); k = k.resize((round(k.width * h / k.height), h), Image.LANCZOS); im.alpha_composite(k, (x, round((547 if n != 'apple' else 545) - h / 2))); x += k.width + 34
            comp.text(d, (64, 654), 'anymeansaudio.com', comp.font(76), track=-.015); comp.text(d, (66, 710), 'No subscription', comp.font(38, 'Medium'), **small); comp.text(d, (66, 1164), 'ArtFreq is included with ArtFreq FX', comp.font(53), track=-.015)
        return comp.layer(p)

    def over(s, a, f):
        for b, e, k, how in s.all:
            if not b <= f <= e: continue
            if b == 0: a = a * (1 - s.shade)
            if how == 'play' and f - b < 10: x = 66 + 1000 * (f - b + 1) / 10; k = k * np.clip((x - np.arange(W, dtype=np.float32)) / 24 + .5, 0, 1)[None, :, None]          # plays in from the left, as ArtFreq would
            a = a * (1 - k[..., 3:]) + k[..., :3]
        for b, e in s.tags:
            if b <= f <= e: a = a * (1 - s.tag[..., 3:]) + s.tag[..., :3]
        for b, k in ((END, s.card), (BOTH, s.names)):
            if f >= b: return a * (1 - k[..., 3:]) + k[..., :3]
        return a


class Film:
    def __init__(s, takes, d3, ad='tag', words=True):
        s.takes, s.d3, s.ad = takes, d3, ad; s.words = Words(ad) if words else None; s.press = 0.; s.curs = {}; s.open_ = {}
        im = cv2.imread(HERE + '/face.png'); im = cv2.resize(im, (150, round(150 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA); s.thumb = im.astype(np.float32) / 255
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); v = .050 + .026 * np.exp(-((y - 700) / 620) ** 2 - ((x - 540) / 700) ** 2); s.ground = v[..., None] * np.float32([.98, .98, 1.04])

    def take(s, n):
        if n not in s.open_: s.open_[n] = Cuts(s.takes, n)
        return s.open_[n]

    # ---- windows -------------------------------------------------------------------------------------------------------------
    def tile(s, a, take, f, crop, at, z, round_=14, light=True, cursor=True):
        """The part `crop` (x, y, w, h in the window's points) of a filmed window, z times, its corner at `at`."""
        im, p = take.picture(f); x, y, w, h = crop; X0, Y0 = at; q = z / take.scale; pw, ph = w * z, h * z; x0, y0, x1, y1 = max(0, int(np.floor(X0))), max(0, int(np.floor(Y0))), min(W, int(np.ceil(X0 + pw))), min(H, int(np.ceil(Y0 + ph)))
        if x1 <= x0 or y1 <= y0: return a
        src = im
        if q < .75: src = cv2.GaussianBlur(im, (0, 0), .42 / q)                                 # sampled finer than the screen: no shimmer
        M = np.float32([[q, 0, (X0 - x * z) - x0 + (q - 1) / 2], [0, q, (Y0 - y * z) - y0 + (q - 1) / 2]]); part = cv2.warpAffine(src, M, (x1 - x0, y1 - y0), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32) / 255
        m = np.zeros((H, W), np.float32); k = Image.new('L', ((x1 - x0) * 2, (y1 - y0) * 2))
        ImageDraw.Draw(k).rounded_rectangle(((X0 - x0) * 2, (Y0 - y0) * 2, (X0 + pw - x0) * 2 - 1, (Y0 + ph - y0) * 2 - 1), round_ * 2, fill=255); m[y0:y1, x0:x1] = np.asarray(k.resize((x1 - x0, y1 - y0), Image.BOX), np.float32) / 255
        win = np.zeros((H, W, 3), np.float32); win[y0:y1, x0:x1] = part
        if light: g = cv2.resize(cv2.GaussianBlur(cv2.resize((win * m[..., None]) ** 2.2, (135, 240), interpolation=cv2.INTER_AREA), (0, 0), 13), (W, H), interpolation=cv2.INTER_CUBIC); a = (np.maximum(a, 0) ** 2.2 + .10 * np.maximum(g, 0)) ** (1 / 2.2)
        rim = np.clip(cv2.GaussianBlur(m, (0, 0), 1.2) - m, 0, 1)[..., None]; a = a * (1 - m[..., None]) + win * m[..., None] + .10 * rim
        if cursor and p:
            px, py, down, kind = p; cx, cy = X0 + (px - x) * z, Y0 + (py - y) * z
            if kind != 'none' and (X0 - 60 <= cx <= X0 + pw + 60 and Y0 - 4 <= cy <= Y0 + ph - 8): s.cursor(a, cx, cy, down, kind)
        return a

    def cursor(s, a, x, y, down, kind, size=2.3):
        s.press += ((1. if down else 0.) - s.press) * .55; key = round(size * (1 - .14 * s.press), 2)
        if key not in s.curs: s.curs[key] = pointer(key)
        o, i, off = s.curs[key]; put = edit.Edit.paste
        if kind == 'file': h = s.thumb; e = np.full((h.shape[0] + 8, h.shape[1] + 8), .9, np.float32); put(None, a, (.92, .92, .94), e, x + 14, y + 14); put(None, a, h, np.full(h.shape[:2], .97, np.float32), x + 18, y + 18)
        sh = cv2.GaussianBlur(np.pad(o, 14), (0, 0), 5) * .55; put(None, a, (0, 0, 0), sh, x - off - 13, y - off - 9); put(None, a, (1, 1, 1), o, x - off, y - off); put(None, a, (.03, .03, .04), i, x - off, y - off)

    def af(s, a, take, f, cursor=True):
        """ArtFreq: its title bar, and right under it the canvas; the row of brush settings between them is left out"""
        z = 948 / 824; a = s.tile(a, take, f, (0, 0, 824, 52), (66, 502), z, 0, cursor=False); return s.tile(a, take, f, (0, 108, 824, 494), (66, 502 + 52 * z), z, 0, cursor=cursor)

    def rows(s, a, take, f, parts, held, y=486, gap=12):
        """parts of one window under each other, each as wide as the words; the last one is the canvas, `held` the picture it shows"""
        at = None; p = take.picture(f)[1]
        for x0, y0, w, h, cur in parts:
            z = 948 / w; a = s.tile(a, take, held if (x0, y0) == parts[-1][:2] else f, (x0, y0, w, h), (66, y), z, 10, cursor=False)
            if cur and p and p[3] != 'none' and x0 <= p[0] <= x0 + w and y0 <= p[1] <= y0 + h: at = 66 + (p[0] - x0) * z, y + (p[1] - y0) * z
            y += round(h * z) + gap
        if at: s.cursor(a, *at, p[2], p[3])                                                     # over all of them, so that no part covers it
        return a

    # single pictures of a window that are not shown: the canvas starts its next pass three pictures before a cut (424, 530, 637), redraws the letters twice in a row (130-135, 159), or is still empty (67, 68). The one next to it stands for them.
    HOLD = {'h-cut': {424: 423, 425: 423, 426: 423, 530: 529, 531: 529, 532: 529, 637: 636, 638: 636, 639: 636}, 'h-type': {130: 129, 131: 129, 132: 133, 134: 135, 159: 158}, 'h-face': {67: 69, 68: 69}}

    CARVE = 329                                                                                     # the picture on which Carve + Draw becomes Carve: its window loses a row of settings, the rest moves up

    def shot(s, f):
        g = s.ground.copy(); tag = s.ad == 'tag'; held = lambda n: s.HOLD[n].get(f, f)
        if f < WINDOW:
            if not tag: return s.three('face', f)
            k = ss(FLAT, WINDOW, f); a = s.three('open', f); return a if k <= 0 else a * (1 - k) + s.af(g, s.take('h-tag'), f, False) * k          # the same picture in the same place: it turns into the window
        if f < DROP:
            if not tag: return s.af(g, s.take('h-face'), held('h-face'))
            return s.af(g, s.take('h-tag'), f, False) if f < TYPE else s.rows(g, s.take('h-type'), f, ((0, 0, 640, 50, False), (853, 162, 254, 71, False), (0, 222, 824, 330, False)), held('h-type'))
        if f < PICS: return s.three('face', f - DROP) if tag else s.three('drop', f)
        if f < CUT: return s.af(g, s.take('h-pics'), f)
        if f < HOLES: d = f < s.CARVE; return s.rows(g, s.take('h-cut'), f, ((0, 0, 408, 43, f < 340), (481, 96 + 32 * d, 230, 51, f < 347), (3, 113 + 16 * d, 457, 199, False)), held('h-cut'))
        if f < BOTH: return s.three('holes', f)
        t, c = s.take('h-tag'), s.take('h-cut')
        if f < END: a = s.tile(g, t, f, (48, 230, 776, 312), (66, 372), 948 / 776, 12, cursor=False); return s.tile(a, c, held('h-cut'), (44, 90, 655, 262), (66, 866), 948 / 655, 12, cursor=False)
        a = g; f = held('h-cut')
        for t, name, crop, x in ((t, (0, 4, 146, 44), (48, 185, 776, 355), 66), (c, (0, 0, 146, 44), (44, 62, 655, 300), 548)):
            a = s.tile(a, t, f, name, (x, 758), 2.1, 8, light=False, cursor=False); a = s.tile(a, t, f, crop, (x, 758 + 98), 466 / crop[2], 8, cursor=False)
        return a

    def three(s, name, f):
        d = f'{s.d3}/{name}'; p = f'{d}/{f:04d}.exr'
        if not os.path.exists(p): p = min((f'{d}/{n}' for n in os.listdir(d) if n.endswith('.exr') and '.part' not in n), key=lambda q: abs(int(os.path.basename(q)[:4]) - f)); s.missing = getattr(s, 'missing', 0) + 1
        a = grade(read_exr(p), f); return a if a.shape[0] == H else cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC)

    def frame(s, f):
        a = np.clip(s.shot(f), 0, 1)
        if s.words: a = s.words.over(a, f)
        return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(k) for k in ('takes', 'd3', 'out')]; p.add_argument('--ad', default='tag', choices=('tag', 'face')); p.add_argument('--frames', default='0-639'); p.add_argument('--stills'); p.add_argument('--no-words', action='store_true'); p.add_argument('--crf', default='8'); p.add_argument('--step', type=int, default=1); p.add_argument('--small', type=float, default=1.); a = p.parse_args()
    s = Film(a.takes, a.d3, a.ad, not a.no_words); cv2.setNumThreads(2)
    if a.stills:
        os.makedirs(a.out, exist_ok=True)
        for f in map(int, a.stills.split(',')): cv2.imwrite(f'{a.out}/{f:04d}.png', s.frame(f)[..., ::-1])
        sys.exit()
    b, e = map(int, a.frames.split('-')); w, h = round(W * a.small / 2) * 2, round(H * a.small / 2) * 2
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(30 / a.step), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', a.crf, '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709', '-color_range', 'tv', a.out], stdin=subprocess.PIPE)
    for f in range(b, e + 1, a.step): im = s.frame(f); ff.stdin.write((im if a.small == 1 else cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)).tobytes())
    ff.stdin.close(); ff.wait()
    if getattr(s, 'missing', 0): print(s.missing, '3D pictures were missing: the nearest one stands in')
