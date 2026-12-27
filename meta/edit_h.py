"""Puts Ad H together: the 3D pictures (scene_h.py), the filmed windows (tools/adreel), the printed sound (page.py), the words.

    python3 edit_h.py <takes dir> <3D dir> <mix.wav> <out.mp4> [--open a|b|c] [--frames 0-639] [--stills 0,60 --to dir] [--no-words]

Nothing in a window is retouched: it is cut out, scaled and laid on a dark ground. Only the pointer is drawn, where the real one was."""
import argparse, os, subprocess, sys
import cv2
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../demo', HERE + '/../hero/tools']
import comp, edit, page
from edit import Take, W, H, ARROW, shape, pointer
from look import read_exr, grade
comp.L = 66
FRAMES, BEAT = 640, 40 / 3
OPEN, WINDOW, TYPE, RISE, DROP, FACE, PAGE, END = 0, 80, 107, 213, 267, 360, 427, 533          # first pictures of the shots
FXW, FXH, AFW, AFH = 720., 440., 1120., 720.
CLEAR = 70                                                                                      # from here the plain lies flat and is the plug-in's own picture


def ss(a, b, x): t = min(1., max(0., (x - a) / (b - a))); return t * t * (3 - 2 * t)


def ease(a, b, x): t = min(1., max(0., (x - a) / (b - a))); return 1 - (1 - t) ** 3


def face_font(size, w='Bold'): return comp.font(size, w) if w != 'Bold' else comp.font(size)


class Words:
    """White over the 3D shots, made with ArtFreq over the windows, black on the printed page."""
    def __init__(s, open_):
        t = comp.T; comp.T = 288; w = lambda rows, k=94, d=104: comp.words(rows, k, d); l = lambda rows, k=88, d=98: comp.lit(rows, k, d)
        hook = w(('We hid a name', 'in this beat'), 94, 104); black = w(('We ran this ad', 'through a spectrogram'), 84, 94); black[..., :3] = black[..., 3:] * .06
        if open_ == 'b': hook[..., :3] = hook[..., 3:] * .06
        s.all = [(OPEN, CLEAR + 2, hook, 'cut'), (WINDOW + 10, 139, l(('We typed it in', 'with ArtFreq FX')), 'play'), (140, RISE - 1, l(('Then one for Sam', 'and one for Maya')), 'cut'),
                 (DROP, FACE - 1, l(('ArtFreq is an instrument', 'that plays pictures'), 76, 90), 'cut'), (PAGE, END - 1, black, 'cut')]
        tag = comp.layer(lambda d, im: comp.text(d, (66, 1236), '3D render', comp.font(30, 'Medium'), fill=(255, 255, 255, 225))); dark = np.clip(cv2.GaussianBlur(tag[..., 3], (0, 0), 9) * 2.6, 0, .6)[..., None]; s.tag = np.concatenate([tag[..., :3], tag[..., 3:] + dark * (1 - tag[..., 3:])], 2)
        s.tags = [(RISE, DROP - 1), (FACE, PAGE - 1)] + ([(0, CLEAR + 2)] if open_ == 'a' else []); comp.T = t; s.card = s.end()

    @staticmethod
    def end():
        def p(d, im):
            e = Image.open(f'{comp.A}/img/artfreq-emblem.png').convert('RGBA'); h = 140; e = e.resize((round(e.width * h / e.height), h), Image.LANCZOS); im.alpha_composite(e, (62, 286))
            comp.text(d, (66 + 172, 286 + 111), 'ArtFreq', comp.font(120), track=-.03); comp.text(d, (66, 512), 'VST3 • AU', comp.font(54, 'Medium'), fill=(255, 255, 255, 230), track=-.01); comp.text(d, (64, 604), 'anymeansaudio.com', comp.font(76), track=-.015)
        return comp.layer(p)

    def over(s, a, f):
        for b, e, k, how in s.all:
            if k is None or not b <= f <= e: continue
            if how == 'play' and f - b < 10: x = 66 + 1000 * (f - b + 1) / 10; k = k * np.clip((x - np.arange(W, dtype=np.float32)) / 24 + .5, 0, 1)[None, :, None]          # plays in from the left, as ArtFreq would
            a = a * (1 - k[..., 3:]) + k[..., :3]
        for b, e in s.tags:
            if b <= f <= e: a = a * (1 - s.tag[..., 3:]) + s.tag[..., :3]
        if f >= END: a = a * (1 - s.card[..., 3:]) + s.card[..., :3]
        return a


class Film:
    def __init__(s, takes, d3, mix, open_='a', words=True):
        s.fx, s.box, s.af, s.d3, s.open = Take(takes, 'h-fx'), Take(takes, 'h-fx-box'), Take(takes, 'h-face'), d3, open_; s.words = Words(open_) if words else None; s.mix = mix; s.rows = None; s.press = 0.; s.curs = {}
        s.fx.zero += 320; s.box.zero += 320; s.af.zero += 320                                                    # the takes run on the song's clock, the ad starts 24 beats into it
        im = cv2.imread(HERE + '/face.png'); im = cv2.resize(im, (150, round(150 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA); s.thumb = im.astype(np.float32) / 255
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); v = .050 + .026 * np.exp(-((y - 700) / 620) ** 2 - ((x - 540) / 700) ** 2); s.ground = v[..., None] * np.float32([.98, .98, 1.04])

    # ---- windows -------------------------------------------------------------------------------------------------------------
    def tile(s, a, take, f, crop, at, z, round_=14, light=True, cursor=True):
        """The part `crop` (x, y, w, h in the window's points) of a filmed window, z times, its corner at `at`."""
        im, p = take.picture(f); x, y, w, h = crop; X0, Y0 = at; q = z / take.scale; pw, ph = w * z, h * z; x0, y0, x1, y1 = max(0, int(np.floor(X0))), max(0, int(np.floor(Y0))), min(W, int(np.ceil(X0 + pw))), min(H, int(np.ceil(Y0 + ph)))
        if x1 <= x0 or y1 <= y0: return a
        src = im
        if q < .75: src = cv2.GaussianBlur(im, (0, 0), .42 / q)                                 # sampled finer than the screen: no shimmer
        M = np.float32([[q, 0, (X0 - x * z) - x0 + (q - 1) / 2], [0, q, (Y0 - y * z) - y0 + (q - 1) / 2]]); part = cv2.warpAffine(src, M, (x1 - x0, y1 - y0), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32) / 255
        m = np.zeros((H, W), np.float32); k = Image.new('L', ((x1 - x0) * 2, (y1 - y0) * 2)); from PIL import ImageDraw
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

    # where the flat plain of the 3D shot puts the plug-in's canvas (scene_h.Copy, its last camera): the cut happens on the same picture
    PLOT = (122 / 1.5, 141 / 1.5, 873 / 1.5, 402 / 1.5)
    MATCH = (8 * (10.6 * 36 / 40 / 1920) ** -1) / (873 / 1.5)                                    # pixels to one of the window's points

    def match(s):
        z = s.MATCH; x, y, w, h = s.PLOT; import math
        flat, D = 8. * 268.5 / 583 * math.log(19000 / 150) / math.log(200), 5.5; up = (D - flat) * .42 + flat * math.log(20000 / 150) / math.log(19000 / 150)      # the height of 20 kHz over the plain's front edge
        return z, 540 - (x + .30 * w) * z, 960 - (up - 2.0) * 1920 / (10.6 * 36 / 40) - y * z

    FACE_AT = (250., 361.)                                                                       # the middle of the picture in ArtFreq's window

    def shot(s, f):
        g = s.ground.copy()
        if f < WINDOW: return s.opening(f)
        if f < TYPE:                                                                            # from the match to the whole window
            z, X, Y = s.match(); k = ease(WINDOW + 1, WINDOW + 12, f); k = k * k * (3 - 2 * k) if k < 1 else 1; z1, X1, Y1 = 1.5, 0., 520.; q = np.exp(np.log(z) * (1 - k) + np.log(z1) * k); t = (z - q) / (z - z1)
            return s.tile(g, s.fx, f, (0, 0, FXW, FXH), (X + (X1 - X) * t, Y + (Y1 - Y) * t), q, 14, cursor=f > WINDOW + 3)
        if f < RISE:                                                                            # the box somebody types in, and under it what that does
            typing = 126 <= f < 145 or f >= 157                                                 # a Mac hides the pointer while you type
            a = s.tile(g, s.fx, f, (54, 92, 418, 348), (66, 688), 948 / 418, 14, cursor=False); return s.tile(a, s.box, f, (478, 128, 242, 50), (66, 482), 948 / 242, 14, cursor=not typing)
        if f < DROP: return s.three(f)
        if f < FACE:                                                                            # the window behind an opening that stands still; it comes closer until the picture fills it
            k = ss(306, 350, f); z = 1080 / 620 * (1.12 ** k); cx, cy = (310 * (1 - k) + s.FACE_AT[0] * k), ((1420 / 2) * 620 / 1080 * (1 - k) + s.FACE_AT[1] * k); my = 500 + 710 * (1 - k) + 390 * k
            x, y = max(0, cx - 540 / z), max(0, cy - (my - 500) / z); return s.tile(g, s.af, f, (x, y, 1080 / z, min(1420 / z, AFH - y)), (0, 500), z, 0)
        if f < PAGE: return s.three(f)
        if f < END: return s.printed(f)
        a = s.tile(g, s.af, 358, (0, 0, AFW, AFH), (66, 668), 880 / AFW, 12, cursor=False); return s.tile(a, s.fx, f, (0, 0, FXW, FXH), (66, 1256), 880 / FXW, 12, cursor=False)          # ArtFreq is not heard here, so it stands still

    def three(s, f):
        p = f'{s.d3}/{f:04d}.exr'
        if not os.path.exists(p): p = min((f'{s.d3}/{n}' for n in os.listdir(s.d3) if n.endswith('.exr') and '.part' not in n), key=lambda q: abs(int(os.path.basename(q)[:4]) - f))
        a = grade(read_exr(p), f); return a if a.shape[0] == H else cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC)

    # ---- the three openings --------------------------------------------------------------------------------------------------
    def opening(s, f):
        z, X, Y = s.match(); k = ss(CLEAR, WINDOW, f); window = lambda: s.tile(s.ground.copy(), s.fx, f, (0, 0, FXW, FXH), (X, Y), z, 14, cursor=False)
        if s.open == 'b': return s.printed_name(f)
        if s.open == 'c': x, y, w, h = s.PLOT; a = s.tile(s.ground.copy(), s.fx, f, s.PLOT, (X + x * z, Y + y * z), z, 0, cursor=False)          # only its canvas, the words stand above it
        else: a = s.three(f)
        return a if k <= 0 else a * (1 - k) + window() * k                                      # the same picture in the same place: it turns into the window

    def strips(s):
        if s.rows is None: s.rows = page.strips(s.mix)
        return s.rows

    def printed(s, f):
        a = np.full((H, W, 3), .965, np.float32)
        for i, (y, h, v) in enumerate(s.strips()):
            n = page.RW * min(1, max(0, (f - PAGE + 5 - i * 2 * BEAT) / (2 * BEAT))); k = np.clip((n - np.arange(page.RW)) / 3, 0, 1)[None]; a[y:y + h, page.X0:page.X0 + page.RW] = (.965 * (1 - k) + (.035 + .965 * v) * k)[..., None]          # loud is light
        k = ss(497, 540, f) * .05
        return a if k <= 0 else cv2.warpAffine(a, np.float32([[1 + k, 0, -540 * k], [0, 1 + k, -490 * k]]), (W, H), flags=cv2.INTER_CUBIC, borderValue=(.965,) * 3)

    def printed_name(s, f):
        """opening b: the first two bars of the finished sound, printed large as they play, exactly where the window has its canvas a moment later"""
        z, X, Y = s.match(); x, y, w, h = s.PLOT; x0, y0, ph = round(X + x * z), round(Y + y * z), round(h * z); pw = W - x0
        if not hasattr(s, 'big'): import soundfile as sf; s.big = page.strip(sf.read(s.mix, dtype='float32')[0].mean(1), 0, pw / (w * z) * 8 * 60 / 135, pw, ph, lo=100, hi=20000)
        a = np.full((H, W, 3), .965, np.float32); n = pw * min(1, .36 + .64 * f / 62); k = np.clip((n - np.arange(pw)) / 3, 0, 1)[None]; a[y0:y0 + ph, x0:] = (.965 * (1 - k) + (.035 + .965 * s.big) * k)[..., None]; return a

    def frame(s, f):
        a = np.clip(s.shot(f), 0, 1)
        if s.words: a = s.words.over(a, f)
        return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(k) for k in ('takes', 'd3', 'mix', 'out')]; p.add_argument('--open', default='a'); p.add_argument('--frames', default='0-639'); p.add_argument('--stills'); p.add_argument('--no-words', action='store_true'); p.add_argument('--crf', default='8'); p.add_argument('--step', type=int, default=1); p.add_argument('--small', type=float, default=1.); a = p.parse_args()
    s = Film(a.takes, a.d3, a.mix, a.open, not a.no_words); cv2.setNumThreads(2)
    if a.stills:
        os.makedirs(a.out, exist_ok=True)
        for f in map(int, a.stills.split(',')): cv2.imwrite(f'{a.out}/{f:04d}.png', s.frame(f)[..., ::-1])
        sys.exit()
    b, e = map(int, a.frames.split('-')); w, h = round(W * a.small / 2) * 2, round(H * a.small / 2) * 2
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(30 / a.step), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', a.crf, '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709', '-color_range', 'tv', a.out], stdin=subprocess.PIPE)
    for f in range(b, e + 1, a.step): im = s.frame(f); ff.stdin.write((im if a.small == 1 else cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)).tobytes())
    ff.stdin.close(); ff.wait()
