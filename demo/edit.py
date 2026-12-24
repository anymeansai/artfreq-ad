"""Puts a demo together: the filmed window (tools/adreel, DemoTakes.h), its pointer, the words, the end card.

    python3 edit.py <plan.py> <takes dir> <out.mp4> [--audio mix.wav] [--frames 0-1199] [--stills 0,60,...]

The plan is a Python file with
    FRAMES  how many pictures
    SHOTS   [(first picture, take, x, w, top), ...]     the window from x, w points wide, across the whole frame, its top edge at `top`
                                                        (always the window's full height, so nothing of it is hidden above or below)
    WORDS   [(first, last, (row, row)), ...]            made with ArtFreq (hero/assets/words)
    CARD    (first, second, third)                      name, formats, website
    FILES   {take: (picture file, first, last)}         what the pointer carries in from outside
Nothing in the window is retouched. Only the pointer is added, where the real one was: a window's picture never contains it."""
import argparse
import importlib.util
import json
import os
import subprocess
import sys
import cv2
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/../hero/tools')
import comp
comp.SIZE, comp.LEAD, comp.WORDS, comp.CARD, comp.CARDS = 94, 102, [], (0, 0, 0, 0), comp.card_f
W, H = 1080, 1920


class Take:
    def __init__(s, d, name):
        s.j = json.load(open(f'{d}/{name}.json')); s.path = f'{d}/{name}.mkv'; s.first = s.j['mainFirst']; s.zero = s.j['marks']['ad0']; s.w, s.h = s.j['width'], s.j['height']; s.scale = s.j['scale']; s.p = {q[0]: q[1:] for q in s.j['pointer']}; s.rd = None; s.at = None; s.last = max(s.p)

    def picture(s, f):
        """Picture f of the ad, read in order (lossless)."""
        n = min(f + s.zero, s.last)
        if s.rd is None or n < s.at or n > s.at + 40:
            if s.rd: s.rd.kill()
            s.rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{(n - s.first) / 30 - .001 if n > s.first else 0}', '-i', s.path, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE); s.at = n - 1; s.im = None
        while s.at < n: s.im = np.frombuffer(s.rd.stdout.read(s.w * s.h * 3), np.uint8).reshape(s.h, s.w, 3); s.at += 1
        return s.im, s.p.get(n)


def shape(points, grow, z):
    """A pointer drawn at 4 times its size: black, with the white edge every system gives it."""
    n = int(40 * z); im = Image.new('L', (n * 4, n * 4)); d = ImageDraw.Draw(im); p = [((x + 6) * z * 4, (y + 6) * z * 4) for x, y in points]; d.polygon(p, fill=255)
    if grow: d.line(p + [p[0], p[1]], fill=255, width=int(grow * z * 4), joint='curve'); [d.ellipse((x - grow * z * 2, y - grow * z * 2, x + grow * z * 2, y + grow * z * 2), fill=255) for x, y in p]
    return np.asarray(im.resize((n, n), Image.LANCZOS)).astype(np.float32) / 255


ARROW = [(0, 0), (0, 17), (3.9, 13.4), (6.5, 19.4), (9.3, 18.2), (6.7, 12.3), (12, 12.1)]
def pointer(z): return shape(ARROW, 2.6, z), shape(ARROW, 0, z), 6 * z


class Edit:
    def __init__(s, plan, takes):
        s.g = plan; s.takes = {n: Take(takes, n) for n in {q[1] for q in plan.SHOTS}}; s.words = [(a, b, comp.lit(r, *((94, 102) if len(max(r, key=len)) < 17 else (80, 90)))) for a, b, r in plan.WORDS]; s.card = [comp.card_f(i) for i in range(3)]; s.curs = {}; s.press = 0.; s.files = {k: s.thumb(v) for k, v in getattr(plan, 'FILES', {}).items()}
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); v = .050 + .026 * np.exp(-((y - 560) / 620) ** 2 - ((x - 540) / 700) ** 2); s.ground = v[..., None] * np.float32([.98, .98, 1.04])

    @staticmethod
    def thumb(path):
        im = cv2.imread(path)[..., ::-1]; w = 230; h = round(w * im.shape[0] / im.shape[1]); return cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

    def shot(s, f): return [q for q in s.g.SHOTS if q[0] <= f][-1]

    def paste(s, a, rgb, k, x, y):
        """With parts of a pixel, so that a slow pointer does not step."""
        h, w = k.shape; M = np.float32([[1, 0, x - np.floor(x)], [0, 1, y - np.floor(y)]]); k = cv2.warpAffine(k, M, (w + 1, h + 1)); rgb = cv2.warpAffine(rgb, M, (w + 1, h + 1)) if isinstance(rgb, np.ndarray) and rgb.ndim == 3 else rgb
        x, y = int(np.floor(x)), int(np.floor(y)); x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w + 1, W), min(y + h + 1, H)
        if x1 <= x0 or y1 <= y0: return
        k = k[y0 - y:y1 - y, x0 - x:x1 - x, None]; c = rgb[y0 - y:y1 - y, x0 - x:x1 - x] if isinstance(rgb, np.ndarray) and rgb.ndim == 3 else np.float32(rgb); a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - k) + c * k

    def frame(s, f):
        _, name, x0, w, top = s.shot(f); t = s.takes[name]; im, p = t.picture(f); z = W / w; hh = round(t.h / t.scale * z)
        M = np.float32([[z / t.scale, 0, -x0 * z], [0, z / t.scale, 0]]); q = z / t.scale
        if q < 1: im = cv2.resize(im, (round(t.w * q), hh), interpolation=cv2.INTER_AREA); l = round(x0 * z); part = im[:, max(l, 0):l + W]
        else: part = cv2.warpAffine(im, M, (W, hh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        part = part.astype(np.float32) / 255; full = hh >= H; a = s.ground.copy(); side = max(0, round(-x0 * z)); m = np.zeros((H, W), np.float32)
        y0, y1 = max(top, 0), min(top + hh, H); m[y0:y1, side:side + part.shape[1]] = 1; win = np.zeros((H, W, 3), np.float32); win[y0:y1, side:side + part.shape[1]] = part[y0 - top:y1 - top]
        if not full:                                               # the light the window throws on the ground behind it
            light = cv2.resize(cv2.GaussianBlur(cv2.resize(win ** 2.2, (135, 240), interpolation=cv2.INTER_AREA), (0, 0), 13), (W, H), interpolation=cv2.INTER_CUBIC); a = (a ** 2.2 + .10 * np.maximum(light, 0)) ** (1 / 2.2); edge = np.clip(cv2.GaussianBlur(m, (0, 0), 1.2) - m, 0, 1)[..., None]; a = a * (1 - m[..., None]) + win * m[..., None] + .10 * edge
        else: a = win
        if p:
            X, Y, down, kind = p; px, py = (X - x0) * z, Y * z + top; s.press += ((1. if down else 0.) - s.press) * .55
            if kind == 'file' and name in s.files:
                h = s.files[name]; k = np.full(h.shape[:2], .9, np.float32); edge = np.zeros((h.shape[0] + 8, h.shape[1] + 8), np.float32); edge[:] = .9; s.paste(a, (.92, .92, .94), edge, px + 14, py + 14); s.paste(a, h, k, px + 18, py + 18)
            if kind != 'none':
                size = s.g.POINTER * (1 - .14 * s.press) * (1.12 if z > 2 else 1); key = round(size, 2)
                if key not in s.curs: s.curs[key] = pointer(key)
                o, i, off = s.curs[key]; sh = cv2.GaussianBlur(np.pad(o, 14), (0, 0), 5) * .55; s.paste(a, (0, 0, 0), sh, px - off - 14 + 1, py - off - 14 + 5); s.paste(a, (1, 1, 1), o, px - off, py - off); s.paste(a, (.03, .03, .04), i, px - off, py - off)
        rng = np.random.default_rng(1000 + f); g = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .7)[..., None] * 1.6; a = np.clip(a + g * .012 * (1 - m[..., None]), 0, 1)
        for b, e, k in s.words:
            if b <= f <= e:
                n = (f - b + 1) * 150 if b else W + 200; ramp = np.clip((n - np.arange(W)) / 60, 0, 1)[None, :, None] * np.clip((e - f + 1) / 5, 0, 1); a = a * (1 - k[..., 3:] * ramp) + k[..., :3] * ramp
        for b, k in zip(s.g.CARD, s.card):
            if f >= b: v = np.clip((f - b + 1) / 4, 0, 1); al = k[..., 3:] * v; a = a * (1 - al) + k[..., :3] * v
        return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(k) for k in ('plan', 'takes', 'out')]; p.add_argument('--audio'); p.add_argument('--frames'); p.add_argument('--stills'); p.add_argument('--crf', default='14'); p.add_argument('--preset', default='slow'); a = p.parse_args()
    spec = importlib.util.spec_from_file_location('plan', a.plan); g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g); e = Edit(g, a.takes)
    if a.stills:
        os.makedirs(a.out, exist_ok=True); [Image.fromarray(e.frame(f)).save(f'{a.out}/{f:04d}.png') for f in map(int, a.stills.split(','))]; sys.exit()
    lo, hi = map(int, a.frames.split('-')) if a.frames else (0, g.FRAMES - 1)
    c = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-']
    if a.audio: c += ['-ss', str(lo / 30), '-i', a.audio, '-c:a', 'aac', '-b:a', '320k', '-ar', '48000']
    c += ['-c:v', 'libx264', '-preset', a.preset, '-crf', a.crf, '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', '-t', str((hi - lo + 1) / 30), a.out]
    ff = subprocess.Popen(c, stdin=subprocess.PIPE)
    for f in range(lo, hi + 1): ff.stdin.write(e.frame(f).tobytes())
    ff.stdin.close(); sys.exit(ff.wait())
