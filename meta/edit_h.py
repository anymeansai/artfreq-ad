"""Puts the two Meta ads together: the filmed windows of the plug-ins (tools/adreel) and of Audacity (meta/audacity), the words.

    python3 edit_h.py <takes dir> <out.mp4> --ad tag|face [--frames 0-639] [--stills 0,60] [--no-words]

tag: opens on the producer tag. face: opens on the face. From ArtFreq FX to the end they are nearly the same.
Every window is shown as it is on a screen, whole or closer, never cut up; nothing in it is retouched. Only the pointer is drawn, where the real one was."""
import argparse, json, os, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../demo', HERE + '/../hero/tools']
import comp, edit
from edit import Take, W, H, pointer
comp.L = 66
FRAMES, BEAT = 640, 40 / 3
USE, DROP, PICS, CUT, SPEC, END = 67, 160, 213, 320, 454, 533          # first pictures of the shots; before USE and from SPEC to END: the finished beat in a spectrogram
TOP = 506                                                              # where every window begins, under the words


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


class Screen:
    """A recording of another program's window (Audacity): picture k is k / 30 s after its playhead started at the left."""
    def __init__(s, d, name): s.j = json.load(open(f'{d}/{name}.json')); s.scale = s.j['scale']; s.w, s.h = s.j['width'] * s.scale, s.j['height'] * s.scale; s.path = f'{d}/{name}.mkv'; s.pipe = None; s.at = -2

    def picture(s, k):
        k = min(max(0, k), s.j['frames'] - 1)
        if s.pipe is None or k < s.at or k > s.at + 40:
            if s.pipe: s.pipe.kill()
            s.pipe = subprocess.Popen(['ffmpeg', '-v', 'fatal', '-ss', f'{max(0, k / 30 - .001)}', '-i', s.path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE); s.at = k - 1
        while s.at < k: s.now = np.frombuffer(s.pipe.stdout.read(s.w * s.h * 3), np.uint8).reshape(s.h, s.w, 3); s.at += 1
        return s.now, None


class Words:
    """White over the spectrogram, made with ArtFreq over the plug-ins' windows."""
    def __init__(s, ad):
        t = comp.T; comp.T = 288; w = lambda rows, k=94, d=104: comp.words(rows, k, d); l = lambda rows, k=88, d=98: comp.lit(rows, k, d); tag = ad == 'tag'
        s.all = [(0, USE - 1, w(('We hid a producer tag', 'in this beat'), 86, 98) if tag else w(('We hid a face', 'in this beat')), 'cut'), (USE, PICS - 1, l(('ArtFreq adds it', 'to the beat')), 'play'),
                 (PICS + 3, CUT - 1, l(('It adds drawings', 'and images too') if tag else ('It adds text', 'and drawings too')), 'play'), (CUT + 3, SPEC - 1, l(('ArtFreq FX cuts letters', 'out of the beat'), 86, 98), 'play'),
                 (SPEC, END - 1, w(('You can see it', 'in a spectrogram')), 'cut')]
        comp.T = t; s.card = s.end()

    @staticmethod
    def end(low=1164):
        def p(d, im):
            e = Image.open(f'{comp.A}/img/artfreq-emblem.png').convert('RGBA'); h = 140; e = e.resize((round(e.width * h / e.height), h), Image.LANCZOS); im.alpha_composite(e, (62, 286)); small = dict(fill=(255, 255, 255, 200), track=-.005)
            comp.text(d, (238, 397), 'ArtFreq', comp.font(120), track=-.03); comp.text(d, (66, 502), 'VST3 • AU', comp.font(54, 'Medium'), track=-.01); x = 66
            for n, h in (('apple', 50), ('windows', 42), ('linux', 50)):
                k = Image.open(f'{comp.A}/img/os-{n}.png').convert('RGBA'); k = k.crop(k.getbbox()); k = k.resize((round(k.width * h / k.height), h), Image.LANCZOS); im.alpha_composite(k, (x, round((547 if n != 'apple' else 545) - h / 2))); x += k.width + 34
            comp.text(d, (64, 654), 'anymeansaudio.com', comp.font(76), track=-.015); comp.text(d, (66, 710), 'No subscription', comp.font(38, 'Medium'), **small); comp.text(d, (66, low), 'ArtFreq is included with ArtFreq FX', comp.font(53), track=-.015)
        return comp.layer(p)

    def over(s, a, f):
        for b, e, k, how in s.all:
            if not b <= f <= e: continue
            if how == 'play' and f - b < 10: x = 66 + 1000 * (f - b + 1) / 10; k = k * np.clip((x - np.arange(W, dtype=np.float32)) / 24 + .5, 0, 1)[None, :, None]          # plays in from the left, as ArtFreq would
            a = a * (1 - k[..., 3:]) + k[..., :3]
        return a * (1 - s.card[..., 3:]) + s.card[..., :3] if f >= END else a


class Film:
    def __init__(s, takes, ad='tag', words=True):
        s.takes, s.ad = takes, ad; s.words = Words(ad) if words else None; s.press = 0.; s.curs = {}; s.open_ = {}
        im = cv2.imread(HERE + '/face.png'); im = cv2.resize(im, (150, round(150 * im.shape[0] / im.shape[1])), interpolation=cv2.INTER_AREA); s.thumb = im.astype(np.float32) / 255
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); v = .050 + .026 * np.exp(-((y - 700) / 620) ** 2 - ((x - 540) / 700) ** 2); s.ground = v[..., None] * np.float32([.98, .98, 1.04])

    def take(s, n):
        if n not in s.open_: s.open_[n] = (Screen if n.startswith('aud-') else Cuts)(s.takes, n)
        return s.open_[n]

    # ---- windows -------------------------------------------------------------------------------------------------------------
    def tile(s, a, take, f, crop, at, z, round_=14, light=True, cursor=True, hand=None):
        """The part `crop` (x, y, w, h in the window's points) of a filmed window, z times, its corner at `at`."""
        im, p = take.picture(f); x, y, w, h = crop; p = take.p.get(hand + take.zero, p) if hand is not None else p; X0, Y0 = at; q = z / take.scale; pw, ph = w * z, h * z; x0, y0, x1, y1 = max(0, int(np.floor(X0))), max(0, int(np.floor(Y0))), min(W, int(np.ceil(X0 + pw))), min(H, int(np.ceil(Y0 + ph)))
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
            if kind != 'none' and (X0 - 60 <= cx <= X0 + pw + 60 and Y0 - 4 <= cy <= Y0 + ph + (110 if py > h or kind == 'file' else -8)):
                n = (hand if hand is not None else f) + take.zero
                for age in range(10):                                                            # a ring round the pointer when the button goes down, as screen recorders draw it; it stays with the pointer in a drag
                    q, r = take.p.get(n - age), take.p.get(n - age - 1)
                    if q and r and q[2] and not r[2] and q[3] not in ('none', 'file'): s.ring(a, cx, cy, age); break
                s.cursor(a, cx, cy, down, kind)
        return a

    @staticmethod
    def ring(a, x, y, age):
        k = 1 - (1 - age / 9) ** 2; R = 16 + 38 * k; b = int(R + 8); x0, y0 = max(0, int(x) - b), max(0, int(y) - b); yy, xx = np.mgrid[y0:min(H, int(y) + b), x0:min(W, int(x) + b)].astype(np.float32)
        m = (np.clip(3.2 - np.abs(np.hypot(xx - x, yy - y) - R), 0, 1) * (1 - age / 10))[..., None]; p = a[y0:y0 + m.shape[0], x0:x0 + m.shape[1]]; p[:] = p * (1 - m) + np.float32([1., .76, .46]) * m

    def cursor(s, a, x, y, down, kind, size=1.9):
        s.press += ((1. if down else 0.) - s.press) * .55; key = round(size * (1 - .14 * s.press), 2)
        if key not in s.curs: s.curs[key] = pointer(key)
        o, i, off = s.curs[key]; put = edit.Edit.paste
        if kind == 'file': h = s.thumb; e = np.full((h.shape[0] + 8, h.shape[1] + 8), .9, np.float32); put(None, a, (.92, .92, .94), e, x + 14, y + 14); put(None, a, h, np.full(h.shape[:2], .97, np.float32), x + 18, y + 18)
        sh = cv2.GaussianBlur(np.pad(o, 14), (0, 0), 5) * .55; put(None, a, (0, 0, 0), sh, x - off - 13, y - off - 9); put(None, a, (1, 1, 1), o, x - off, y - off); put(None, a, (.03, .03, .04), i, x - off, y - off)

    def win(s, a, take, f, x=20, y=TOP, w=1040, cursor=True, hand=None):
        """The whole window as it is on somebody's screen. Never cut parts out of it and put them together again: "FAKE parts instead of the real plug-in"."""
        W0, H0 = take.w / take.scale, take.h / take.scale; return s.tile(a, take, f, (0, 0, W0, H0), (x, y), w / W0, 12 * w / 1040, light=w > 500, cursor=cursor, hand=hand)

    def view(s, a, take, f, cam, shown):
        """The same window, and how close the eye is to it. cam: (picture, times larger than the whole window, the place across the window that is in the middle), ...
        It only moves towards what the hand is doing, or away from it, and rests in between. The window's top edge stays where it is."""
        z, x = cam[0][1:]
        for (f0, z0, x0), (f1, z1, x1) in zip(cam, cam[1:]):
            if f >= f0: k = 1 - (1 - min(1., max(0., (f - f0) / (f1 - f0)))) ** 3 if z1 > z0 and f1 - f0 < 9 else ss(f0, f1, f); z, x = z0 * (z1 / z0) ** k, x0 + (x1 - x0) * k
        w = 1040 * z; X = 20 if z <= 1.0001 else min(20, max(1060 - w, 540 - x * w)); return s.win(a, take, shown, X, TOP, w, hand=f if shown != f else None)

    # Single pictures of a window that are not shown, and the one next to it that stands for them (with the true pointer): the plug-in swaps its quick preview for the measured
    # picture and back within two or three pictures, because filming is slower than real time. FX: ArtFreq FX draws its playhead three pictures ahead of what is heard.
    HOLD = {'i-tag': {79: 78, 127: 126}, 'i-text': {269: 268}}; FX = 3

    CAM = {'i-tag': ((USE, 1, .5), (DROP, 1, .5), (DROP + 7, 1.42, .374)),
           'i-face': ((USE, 1, .5), (DROP, 1, .5), (DROP + 7, 1.36, .516)),
           'i-draw': ((PICS, 1.5, .30), (245, 1.5, .30), (257, 1, .5)),
           'i-text': ((PICS, 1, .5), (CUT, 1, .5)),
           'i-cut': ((CUT, 1, .5), (DROP * 3, 1, .5))}

    def shot(s, f):
        g = s.ground.copy(); tag = s.ad == 'tag'; held = lambda n: s.HOLD.get(n, {}).get(f, f); see = lambda n, late=0: s.view(g, s.take(n), f - late, s.CAM[n], held(n) - late)
        if f < USE: return s.win(g, s.take('aud-open-' + s.ad), f)
        if f < PICS: return see('i-tag' if tag else 'i-face')
        if f < CUT: return see('i-draw' if tag else 'i-text')
        if f < SPEC: return see('i-cut', s.FX)
        if f < END: return s.win(g, s.take('aud-end-' + s.ad), round(f - 32 * BEAT), *((56, TOP, 968) if tag else ()))          # two tracks are taller: a little smaller, or Meta's buttons lie over the lower YOU
        a = s.win(g, s.take('i-play-tag'), f, 66, 762, 466, False); return s.win(a, s.take('i-cut'), f - s.FX, 548, 762, 466, False)

    def frame(s, f):
        a = np.clip(s.shot(f), 0, 1)
        if s.words: a = s.words.over(a, f)
        return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(k) for k in ('takes', 'out')]; p.add_argument('--ad', default='tag', choices=('tag', 'face')); p.add_argument('--frames', default='0-639'); p.add_argument('--stills'); p.add_argument('--no-words', action='store_true'); p.add_argument('--crf', default='8'); p.add_argument('--step', type=int, default=1); p.add_argument('--small', type=float, default=1.); a = p.parse_args()
    s = Film(a.takes, a.ad, not a.no_words); cv2.setNumThreads(2)
    if a.stills:
        os.makedirs(a.out, exist_ok=True)
        for f in map(int, a.stills.split(',')): cv2.imwrite(f'{a.out}/{f:04d}.png', s.frame(f)[..., ::-1])
        sys.exit()
    b, e = map(int, a.frames.split('-')); w, h = round(W * a.small / 2) * 2, round(H * a.small / 2) * 2
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{h}', '-r', str(30 / a.step), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', a.crf, '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709', '-color_range', 'tv', a.out], stdin=subprocess.PIPE)
    for f in range(b, e + 1, a.step): im = s.frame(f); ff.stdin.write((im if a.small == 1 else cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)).tobytes())
    ff.stdin.close(); ff.wait()
