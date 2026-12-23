"""The sound of Ad E: the track, ArtFreq playing the drawing on screen, and what you see being touched.

    python3 mix.py <track.mp3> <sfx dir> <artfreq dir> <out.wav> [--stems <dir>]

track     "Rising Forest", Diego Nava, 124 BPM (Mixkit). Its drop, 46.453 s in, lands on frame 218.
sfx       <id>.wav from Mixkit, see sounds.md
artfreq   the plug-in's own output (tools/adreel --takes e-play): line32/128/512.wav, the painted line
          at three densities, and final.wav, one pass over the finished drawing: 2 bars at 124 BPM
Music, effects and recordings are not in the repository: their licence lets them be used, not passed on."""
import argparse, os, subprocess
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve

R = 48000; FPS = 30; BEAT = 60 / 124; END = 15.0; N = int(END * R)
DROP = 15 * BEAT; TRACK_DROP = 46.453
at = lambda f: f / FPS
db = lambda v: 10 ** (v / 20)
T = np.arange(N) / R


def load(p, a=0, t=None):
    c = ['ffmpeg', '-v', 'error'] + (['-ss', f'{a:.5f}'] if a else []) + ['-i', p] + (['-t', str(t)] if t else []) + ['-ac', '2', '-ar', str(R), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)


def filt(x, kind, f, order=2): return sosfilt(butter(order, f, kind, fs=R, output='sos'), x, axis=0)
def fade(x, a=.002, b=.02):
    x = x.copy(); n, m = max(1, int(a * R)), max(1, int(b * R)); x[:n] *= np.linspace(0, 1, n)[:, None]; x[-m:] *= np.linspace(1, 0, m)[:, None]; return x
def pitch(x, semi):
    r = 2 ** (semi / 12); i = np.arange(0, len(x) - 1, r); return np.stack([np.interp(i, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)
def pan(x, p): return x * np.array([np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)]) * 2 ** .5
def curve(pts): f, v = zip(*pts); return np.interp(T, np.array(f) / FPS, v)[:, None]


class Bus(dict):
    def put(s, bus, x, t, gain=0., peak=None):
        """Lay x on a bus so that its start (or its moment `peak`, in s) falls at second t."""
        b = s.setdefault(bus, np.zeros((N, 2))); i = int(round((t - (peak or 0)) * R)); a = max(0, -i); n = min(len(x) - a, N - max(i, 0))
        if n > 0: b[max(i, 0):max(i, 0) + n] += x[a:a + n] * db(gain)


def room(x, length=1.4, bright=6000, seed=1):
    g = np.random.default_rng(seed); n = int(length * R); ir = g.normal(0, 1, (n, 2)) * np.exp(-6.9 * np.arange(n) / n)[:, None]
    ir = filt(filt(ir, 'low', bright), 'high', 350); ir[:int(.012 * R)] = 0; ir /= np.sqrt((ir ** 2).sum(0)); return np.stack([fftconvolve(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1)


def build(track, sfx, art):
    b = Bus(); fx = lambda i, a=0, t=None: load(f'{sfx}/{i}.wav', a, t); norm = lambda x: x / np.abs(x).max()
    # ---- the track: muffled behind the first shot, open on the first bar, silent before the drop
    m = load(track, TRACK_DROP - DROP, END + .1)[:N]; m = np.pad(m, ((0, N - len(m)), (0, 0)))
    dark = filt(m, 'low', 420, 4); o = curve([(0, 0), (30, .10), (43, .55), (44, 1), (450, 1)]) ** 1.5
    m = dark * (1 - o) * 1.25 + m * o; tail = room(m * curve([(0, 0), (196, 0), (199, 1), (203, 1), (203.3, 0), (450, 0)]), 1.1)
    m = m * curve([(0, 1), (202.7, 1), (203.2, 0), (217.7, 0), (217.75, 1), (450, 1)])
    # the kick and bass alone still hum under the riser while the window is apart
    b['music'] = (m + tail * .5) * curve([(0, 1.05), (44, 1.3), (160, 1.3), (203, 1.2), (217, 1), (275, 1), (277, .80), (303, .84), (320, 1), (441, 1), (450, .0)])
    # ---- the line, as ArtFreq plays it
    L = {d: load(f'{art}/line{d}.wav') for d in (32, 128, 512)}; hold = {d: norm(x[int(.3 * R):int(3.6 * R)]) for d, x in L.items()}
    for f, g, wob in ((0, -11, 1), (14.5, -14, .8), (29, -15, .7)):               # plucked with the picture, on the beat
        x = hold[32][:int(1.3 * R)].copy(); t = np.arange(len(x)) / R; e = np.exp(-t / .26) * (1 + .5 * wob * np.sin(2 * np.pi * 9 * t) * np.exp(-t / .3)); x = fade(x * e[:, None], .003, .1)
        b.put('art', x, at(f), g)
        b.put('art', pitch(hold[128], -12)[:len(x)] * e[:len(x), None], at(f), g - 5)
    n8 = [47 + j * BEAT * FPS / 2 for j in range(8)]                               # Density: more lines, thicker sound
    for j, f in enumerate(n8):
        d = 32 if j < 2 else 128 if j < 5 else 512; k = j * int(.11 * R); x = hold[d][k:k + int(.30 * R)]; e = np.exp(-np.arange(len(x)) / R / .085)[:, None]
        b.put('art', pan(fade(x * e, .002, .04), (-1) ** j * .35), at(f), -17 + j * .9)
    x = hold[512][:int(.62 * R)]; e = np.sin(np.pi * np.clip(np.arange(len(x)) / len(x), 0, 1)) ** .7; b.put('art', x * e[:, None], at(114), -15)   # the brush lays it down
    x = hold[32][:int(.50 * R)].copy(); t = np.arange(len(x)) / R; b.put('art', fade(x * (np.exp(-t / .16) * (1 + .4 * np.sin(2 * np.pi * 14 * t)))[:, None], .002, .05), at(203), -8)     # alone in the dark
    # ---- the drawing, as ArtFreq plays it: the line from 15, the hand from 19. It breathes with the kick
    h = load(f'{art}/final.wav'); h = norm(filt(h, 'high', 170)); beat = (T / BEAT) % 1; duck = (1 - .55 * np.exp(-beat / .16))[:, None]
    g = np.interp(np.arange(len(h)) / R / BEAT, [0, 3.9, 4.0, 8, 9], [db(-9), db(-9), db(1.5), db(-.5), db(-3)]); a = np.zeros((N, 2)); i = int(DROP * R); n = min(len(h), N - i); a[i:i + n] = (h * g[:, None])[:n]
    b['hand'] = (a + room(a, 1.6) * .35) * duck
    i = int(4 * BEAT * R); x = filt(h[i:i + int(.62 * R)], 'low', 900, 2); x = fade(x * np.linspace(.1, 1, len(x))[:, None] ** 1.5, .01, .05); b.put('fx', norm(x), at(152), -13)   # behind the door: the hand layer switched on
    # ---- things touched
    tap, click, lock = norm(fx(2585, 0, .3)), norm(fx(2582, 0, .5)), norm(fx(2858))
    for j, f in enumerate(n8): b.put('fx', pan(filt(pitch(tap, 3 + j), 'high', 900), (-1) ** j * .3), at(f), -15)
    b.put('fx', click, at(105), -9); b.put('fx', pitch(tap, -7), at(105), -11)
    b.put('fx', norm(fx(1489)), at(122), -14, peak=.71)
    b.put('fx', lock, at(137), -10, peak=.22); b.put('fx', pitch(tap, -9), at(137), -9)
    b.put('fx', click, at(152), -10)
    # ---- apart
    b.put('fx', norm(fx(1492)), at(165), -8, peak=1.07); b.put('fx', filt(norm(fx(1143)), 'high', 45), at(163), -9, peak=.55)
    for j, f in enumerate((163, 165.5, 168, 170.5, 173)): b.put('fx', pan(pitch(lock, 2 + 1.5 * j), (-.6, .5, -.3, .6, 0)[j]), at(f), -17, peak=.22)
    b.put('fx', norm(fx(677, 0, 3.)), at(163), -16)
    b.put('fx', filt(norm(fx(790)), 'high', 160), at(203), -10, peak=2.555)
    b.put('fx', click, at(200), -5); b.put('fx', pitch(tap, -10), at(200), -4)     # Play
    x = fx(677, .05, 1.2)[::-1]; b.put('fx', fade(norm(x) * (np.linspace(0, 1, len(x)) ** 3)[:, None], .01, .004), at(217.8), -10, peak=len(x) / R)
    # ---- the drop, the hand, the slam
    b.put('low', norm(fx(563)), DROP, -8, peak=.155); b.put('low', norm(fx(1143)), DROP, -8, peak=.55)
    b.put('fx', norm(fx(1492)), DROP - .02, -13, peak=1.07)
    b.put('fx', norm(fx(169)), 19 * BEAT, -15, peak=.78); b.put('low', norm(fx(563)), 19 * BEAT, -14, peak=.155); b.put('fx', norm(fx(677, 0, 2.5)), 19 * BEAT, -15)
    b.put('fx', norm(fx(2636)), at(357), -13, peak=.31); b.put('fx', norm(fx(1492)), at(362.5), -11, peak=1.07)
    for f, g, s in ((360, -14, 3), (361.5, -13, 1), (363, -8, -3)): b.put('fx', pitch(lock, s), at(f), g, peak=.22)
    b.put('low', norm(fx(563)), 25 * BEAT, -8, peak=.155); b.put('fx', norm(fx(677, 0, 3.)), 25 * BEAT, -12)
    x = pitch(hold[128], -12)[:int(1.6 * R)]; t = np.arange(len(x)) / R; b.put('art', fade(x * np.exp(-t / .5)[:, None], .003, .1), 25 * BEAT, -17)
    b['art'] = b['art'] + room(b['art'], 1.8) * .55; b['fx'] = b['fx'] + room(b['fx'], 1.0) * .22; b['low'] = filt(b['low'], 'high', 32)
    return b


def loud(x):
    p = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-f', 'f32le', '-ar', str(R), '-ac', '2', '-i', '-', '-af', 'ebur128=peak=true', '-f', 'null', '-'], input=x.astype(np.float32).tobytes(), capture_output=True).stderr.decode().split('Summary')[-1]
    v = lambda k: float(p.split(k)[1].split()[0]); return v('I:'), v('LRA:'), v('Peak:')


def limit(x, ceiling=db(-1.6), look=.004, release=.08):
    """Look-ahead peak limiter on the four-times oversampled peak."""
    from scipy.signal import resample_poly
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    pk = np.abs(resample_poly(x, 4, 1, axis=0)).max(1).reshape(-1, 4).max(1); g = np.minimum(1, ceiling / np.maximum(pk, 1e-9)); w = int(look * R); g = minimum_filter1d(g, 2 * w + 1)
    a = np.exp(-1 / (release * R)); out = np.empty_like(g); y = 1.
    for i, v in enumerate(g): y = v if v < y else 1 - (1 - y) * a if 1 - (1 - y) * a < v else v; out[i] = y
    return x * uniform_filter1d(out, w)[:, None]


if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(k) for k in ('track', 'sfx', 'art', 'out')]; p.add_argument('--stems'); p.add_argument('--lufs', type=float, default=-14.); a = p.parse_args()
    from scipy.io import wavfile
    b = build(a.track, a.sfx, a.art); x = sum(b.values()); g = 0.
    for _ in range(4): i, lra, tp = loud(limit(x * db(g))); g += a.lufs - i
    y = limit(x * db(g)); i, lra, tp = loud(y); print(f'{i} LUFS, range {lra}, true peak {tp} dBTP, gain {g:.1f}')
    wavfile.write(a.out, R, (np.clip(y, -1, 1) * 32767).astype(np.int16))
    k = lambda v: 20 * np.log10(np.sqrt(np.mean(v ** 2)) + 1e-9)
    print('shot      ', *(f'{n:>7}' for n in b))
    for n, s, e in (('line', 0, 44), ('density', 44, 102), ('brush', 102, 131), ('add', 131, 145), ('layers', 145, 160), ('explode', 160, 189), ('play', 189, 203), ('gap', 203, 218), ('draw', 218, 276), ('hand', 276, 334), ('snap', 334, 363), ('card', 363, 450)): print(f'{n:10}', *(f'{k(v[int(at(s) * R):int(at(e) * R)] * db(g)):7.1f}' for v in b.values()))
    if a.stems:
        os.makedirs(a.stems, exist_ok=True)
        for n, v in b.items(): wavfile.write(f'{a.stems}/{n}.wav', R, (np.clip(v * db(g), -1, 1) * 32767).astype(np.int16))
