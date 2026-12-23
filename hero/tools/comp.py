"""Rendered frames -> graded frames with the words -> video.

    python3 comp.py <exr dir> <out.mp4> [--audio mix.wav] [--size 1080] [--frames 0-449] [--crf 14]
    python3 comp.py <exr dir> <out dir> --stills 0,250,400
    python3 comp.py <film without words.mp4> <out.mp4> --audio ...      (new words on a finished film)
    --clean: without any words      --ad f: the words of Ad F (frames 0-928); --ad e2: Ad E re-worded

The words are flat, white and still, and come and go with the cuts. Positions are for 1080x1920 and
keep clear of the bars, buttons and captions that Reels, TikTok and Shorts lay over a video."""
import argparse, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from look import read_exr, grade

HERE = os.path.dirname(os.path.abspath(__file__)); A = HERE + '/../assets'
def font(size, face='SemiBold'): return ImageFont.truetype(f'{A}/fonts/SpaceGrotesk-{face}.ttf', size)

L, T = 80, 290                                                      # where every line of copy starts
WORDS = [                                                           # first frame, last frame, rows; "cut": on and off with the picture
    (0, 41, ('This line', 'is a sound.'), ''),
    (87, 115, ('Draw it.',), 'cut'),
    (116, 144, ('Or add', 'a picture.'), 'cut'),
    (160, 188, ('It all', 'becomes sound.'), 'cut'),
    (278, 330, ('This hand', 'is a sound.'), ''),
]
SIZE, LEAD = 114, 122
CARD = (363, 370, 377, 377)                                         # the name lands with the slam, the rest on the next two half beats
SMALL = 'Instrument plug-in for VST3 and AU'
WORDS_F = [                                                         # what we would say to another producer, not slogans; under it, smaller, a fact
    (0, 98, ('We put a face', 'in this song'), 'cut', '3D spectrogram of the song after ArtFreq FX'),
    (116, 205, ('ArtFreq plays', 'what you draw'), 'cut', 'VST3 and AU instrument'),
    (232, 341, ('You can drop in', 'a picture too'), 'cut', ''),
    (349, 436, ('ArtFreq FX goes', 'on your mix'), 'cut', 'The effect that comes with ArtFreq Pro'),
    (468, 577, ('It mutes the song', 'where the face is'), 'cut', ''),
    (582, 690, ('Carve + Draw also', 'plays the face'), 'cut', ''),
    (756, 810, ('This is how it looks', 'in the plug-in'), 'cut', ''),
]
CARD_F = (813, 820, 827, 834)
WORDS_E2 = [                                                        # Ad E again, said the way we would say it
    (0, 41, ('We drew', 'this sound'), ''),
    (87, 144, ('You can draw',), 'cut'),
    (116, 144, ('', 'or add a picture'), 'cut'),
    (278, 330, ('This hand is', 'all sine waves'), ''),
]


def text(d, xy, s, f, fill=(255, 255, 255, 255), track=0.):
    """One row with its cap height sitting on the grid; track is letterspacing in em."""
    x, y = xy
    for i, c in enumerate(s):
        d.text((x, y), c, font=f, fill=fill, anchor='ls'); x += f.getlength(s[i:i + 2]) - f.getlength(s[i + 1:i + 2]) + track * f.size if i + 1 < len(s) else 0
    return x + f.getlength(s[-1])


def layer(paint):
    im = Image.new('RGBA', (1080, 1920)); paint(ImageDraw.Draw(im), im); a = np.asarray(im, np.float32) / 255; a[..., :3] *= a[..., 3:]; return a


def words(rows, size=SIZE, lead=LEAD, small=''):
    def p(d, im):
        for i, r in enumerate(rows): r and text(d, (L - size * .04, T + size * .74 + i * lead), r, font(size), track=-.022)
        if small: text(d, (L, T + size * .74 + (len(rows) - 1) * lead + 68), small, font(38, 'Medium'), fill=(255, 255, 255, 205), track=-.005)
    return layer(p)


def card(part):
    def p(d, im):
        if part == 0:
            e = Image.open(f'{A}/img/artfreq-emblem.png').convert('RGBA'); h = 150; e = e.resize((round(e.width * h / e.height), h), Image.LANCZOS); im.alpha_composite(e, (L - 4, 300))
            text(d, (L + 184, 300 + 118), 'ArtFreq', font(126), track=-.03)
        if part == 1: text(d, (L - 3, 578), 'Draw in sound.', font(92), track=-.022)
        if part == 2: text(d, (L, 656), SMALL, font(44, 'Medium'), fill=(255, 255, 255, 217), track=-.005)
        if part == 3: text(d, (L - 2, 742), 'anymeansaudio.com', font(64), track=-.015)
    return layer(p)


def card_f(part):
    def p(d, im):
        if part == 1: text(d, (L - 2, 572), 'Put a picture in your song', font(72), track=-.02)
        if part == 2: [text(d, (L, y), s, font(40, 'Medium'), fill=(255, 255, 255, 217), track=-.005) for y, s in ((644, 'VST3 and AU plug-ins'), (696, 'ArtFreq FX comes with ArtFreq Pro'))]
        if part == 3: text(d, (L - 2, 796), 'anymeansaudio.com', font(64), track=-.015)
    return card(0) if part == 0 else layer(p)


def card_e2(part):
    def p(d, im):
        if part == 1: text(d, (L - 2, 572), 'Put a picture in your song', font(72), track=-.02)
        if part == 2: text(d, (L, 644), SMALL, font(40, 'Medium'), fill=(255, 255, 255, 217), track=-.005)
        if part == 3: text(d, (L - 2, 742), 'anymeansaudio.com', font(64), track=-.015)
    return card(0) if part == 0 else layer(p)


class Titles:
    def __init__(s): s.w = [(a, b, words(r, SIZE, LEAD, *small), how) for a, b, r, how, *small in WORDS]; s.c = [CARDS(i) for i in range(4)]

    def over(s, rgb, f):
        """rgb 0..1, finished picture. Text is laid on last, so nothing in the grade touches it."""
        h, w = rgb.shape[:2]
        def put(a, k, zoom=1.):
            nonlocal rgb
            if k <= 0: return
            if zoom != 1: a = cv2.warpAffine(a, np.float32([[zoom, 0, (1 - zoom) * L], [0, zoom, (1 - zoom) * 375]]), (1080, 1920), flags=cv2.INTER_LINEAR)
            if w != 1080: a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
            rgb = rgb * (1 - a[..., 3:] * k) + a[..., :3] * k
        for a, b, im, how in s.w:
            if a <= f <= b: put(im, 1 if how == 'cut' else min(1, (f - a + 1) / 3 if a else 1, (b - f + 1) / 4))
        for i, im in enumerate(s.c):
            if f >= CARD[i]: put(im, 1, 1 + .04 * max(0, 1 - (f - CARD[0]) / 4) ** 2 if i == 0 else 1)
        return rgb


CARDS = card; BLOOM = .10
def finish(path, f, titles, size):
    a = path if isinstance(path, np.ndarray) else grade(read_exr(path), f, bloom_amount=BLOOM); h = size * 16 // 9
    if a.shape[1] != size: a = np.clip(cv2.resize(a, (size, h), interpolation=cv2.INTER_LANCZOS4 if a.shape[1] < size else cv2.INTER_AREA), 0, 1)
    return (np.clip(titles.over(a, f), 0, 1) * 255 + .5).astype(np.uint8)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('src'); p.add_argument('out'); p.add_argument('--audio'); p.add_argument('--size', type=int, default=1080); p.add_argument('--frames', default='0-449'); p.add_argument('--stills'); p.add_argument('--clean', action='store_true'); p.add_argument('--ad', default='e'); p.add_argument('--crf', default='14'); p.add_argument('--step', type=int, default=1, help='only every n-th picture was rendered (a rough cut)'); a = p.parse_args()
    if a.ad == 'f': WORDS, CARD, CARDS, SIZE, LEAD, BLOOM = WORDS_F, CARD_F, card_f, 94, 102, .055; a.frames = '0-928' if a.frames == '0-449' else a.frames
    if a.ad == 'e2': WORDS, CARDS = WORDS_E2, card_e2
    t = Titles()
    if a.clean: t.w = t.c = []                                      # the picture alone, to put other words on
    if a.stills:
        os.makedirs(a.out, exist_ok=True)
        for f in map(int, a.stills.split(',')): Image.fromarray(finish(f'{a.src}/{f:04d}.exr', f, t, a.size)).save(f'{a.out}/{f:04d}.png')
        sys.exit()
    from concurrent.futures import ThreadPoolExecutor
    lo, hi = map(int, a.frames.split('-')); h = a.size * 16 // 9
    c = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{a.size}x{h}', '-r', '30', '-i', '-']
    if a.audio: c += ['-ss', str(lo / 30), '-i', a.audio, '-c:a', 'aac', '-b:a', '320k', '-ar', '48000']
    c += ['-c:v', 'libx264', '-preset', 'slow', '-crf', a.crf, '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_int', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', '-t', str((hi - lo + 1) / 30), a.out]
    ff = subprocess.Popen(c, stdin=subprocess.PIPE)
    if os.path.isfile(a.src):                                       # a film without words: put them on it
        rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', a.src, '-vf', 'scale=in_color_matrix=bt709:in_range=tv:out_range=pc:flags=bicubic+accurate_rnd+full_chroma_int+full_chroma_inp', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        for f in range(hi + 1):
            b = rd.stdout.read(1080 * 1920 * 3)
            if f >= lo: ff.stdin.write(finish(np.frombuffer(b, np.uint8).reshape(1920, 1080, 3).astype(np.float32) / 255, f, t, a.size).tobytes())
        ff.stdin.close(); sys.exit(ff.wait())
    with ThreadPoolExecutor(3) as ex:
        for k in range(lo, hi + 1, 12):
            for im in ex.map(lambda f: finish(f'{a.src}/{f - f % a.step:04d}.exr', f, t, a.size), range(k, min(k + 12, hi + 1))): ff.stdin.write(im.tobytes())
    ff.stdin.close(); sys.exit(ff.wait())
