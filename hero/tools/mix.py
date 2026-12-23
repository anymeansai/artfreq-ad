"""The sound of Ad E: the track, ArtFreq playing the drawing on screen, and what you see being touched.

    python3 mix.py <track.mp3> <sfx dir> <artfreq dir> <out.wav> [--stems <dir>]

track     "Rising Forest", Diego Nava, 124 BPM (Mixkit). Its drop, 46.453 s in, lands on frame 218.
sfx       <id>.wav from Mixkit, see sounds.md
artfreq   the plug-in's own output (tools/adreel --takes e-play): line16/32/128/512.wav, the
          painted line at four densities (at 16 it is a single sine), and final.wav, one pass over the finished drawing: 2 bars at 124 BPM
Music, effects and recordings are not in the repository: their licence lets them be used, not passed on."""
import argparse, os, subprocess
import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve

R = 48000; FPS = 30; BEAT = 60 / 124; END = 15.0; N = int(END * R)
TUNE = -.14                                                          # semitones: ArtFreq's nearest line to D#6
DROP = 15 * BEAT; TRACK_DROP = 46.453
at = lambda f: f / FPS
db = lambda v: 10 ** (v / 20)
T = np.arange(N) / R


def load(p, a=0, t=None):
    c = ['ffmpeg', '-v', 'error'] + (['-ss', f'{a:.5f}'] if a else []) + ['-i', p] + (['-t', str(t)] if t else []) + ['-ac', '2', '-ar', str(R), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)


def filt(x, kind, f, order=2): return sosfilt(butter(order, f, kind, fs=R, output='sos'), x, axis=0)
def hz(x): return sosfiltfilt(butter(3, 220, 'high', fs=R, output='sos'), x, axis=0)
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
    dark = filt(m, 'low', 420, 4); o = curve([(0, 0), (30, .10), (43, .55), (44, 1), (436, 1), (449, .15), (450, .1)]) ** 1.5
    m = dark * (1 - o) * 1.25 + m * o; tail = room(m * curve([(0, 0), (196, 0), (199, 1), (203, 1), (203.3, 0), (450, 0)]), 1.1)
    m = m + (db(3.5) - 1) * sosfiltfilt(butter(1, 300, 'high', fs=R, output='sos'), m, axis=0) * curve([(0, 0), (217.7, 0), (217.75, 1), (450, 1)])
    m = m * curve([(0, 1), (202.7, 1), (203.2, 0), (217.7, 0), (217.75, 1), (450, 1)])
    # it dips under the hand's own sound, and for a moment before the slam
    b['music'] = (m + tail * .5) * curve([(0, 1.05), (44, 1.0), (145, 1.0), (203, .90), (217, 1), (288, 1), (291, .85), (306, .85), (318, 1), (355, 1), (356.4, .4), (362.6, .4), (363, 1), (390, 1), (393, .88), (421, .88), (428, 1), (449.5, 1), (450, .0)])
    # ---- the line, as ArtFreq plays it
    L = {d: load(f'{art}/line{d}.wav') for d in (16, 32, 128, 512)}; hold = {d: norm(x[int(.3 * R):int(3.6 * R)]) for d, x in L.items()}
    one = norm(pitch(hold[16], TUNE)); low1 = pitch(one, -12); low2 = pitch(low1, -12)      # at 16 lines the painted line is a single sine: D#6
    def pluck(f, g, decay, wob, rate, under):
        n = int(min(1.3, decay * 5) * R); t = np.arange(n) / R; e = (np.exp(-t / decay) * (1 + wob * np.sin(2 * np.pi * rate * t) * np.exp(-t / .3)))[:, None]
        for x, a in ((one, 0), (low1, under), (low2, under - 2)): x = np.pad(x[:n], ((0, max(0, n - len(x))), (0, 0))); b.put('art', fade(x * e, .004, .1), at(f), g + a)
    for f, g, wob in ((0, -11, .5), (14.5, -14, .4), (29, -15, .35)): pluck(f, g, .26, wob, 9, -3)      # plucked with the picture, on the beat
    n8 = [BEAT * FPS * q for q in (3.25, 3.75, 4.25, 4.75)]                         # Density: twice the lines each time, thicker sound
    for j, (f, d) in enumerate(zip(n8, (32, 128, 128, 512))):
        k = j * int(.11 * R); x = hold[d][k:k + int(.34 * R)]; e = np.exp(-np.arange(len(x)) / R / .11)[:, None]; b.put('art', pan(fade(x * e, .002, .04), (-1) ** j * .35), at(f), -15 + j * 1.6)
    x = hold[512][:int(1.0 * R)]; e = np.sin(np.pi * np.clip(np.arange(len(x)) / len(x), 0, 1)) ** .7; b.put('art', x * e[:, None], at(85.5), -14)   # the brush lays it down
    pluck(203, -13, .16, .4, 14, -6)                                                # alone in the dark
    # ---- the drawing, as ArtFreq plays it: the line from 15, the hand from 19. It breathes with the kick
    h = load(f'{art}/final.wav'); h = norm(filt(h, 'high', 170)); beat = (T / BEAT) % 1; duck = (1 - .55 * np.exp(-beat / .16))[:, None]
    g = np.interp(np.arange(len(h)) / R / BEAT, [0, 3.99, 4.01, 4.85, 5.05, 8, 9], [db(-9), db(-9), db(8), db(6.5), db(0), db(-.5), db(-3)]); a = np.zeros((N, 2)); i = int(DROP * R); n = min(len(h), N - i); a[i:i + n] = (h * g[:, None])[:n]; g2 = np.interp(np.arange(len(h)) / R / BEAT, [0, .5, 3.9, 4.0, 4.85, 5.05, 7, 8], [0, db(-6), db(-6), db(5), db(4), db(-3), db(-3), 0]); i = int(23 * BEAT * R); n = min(len(h), N - i); a[i:i + n] += (h * g2[:, None])[:n]
    b['hand'] = (a + room(a, 1.6) * .35) * duck
    i = int(4 * BEAT * R); x = filt(h[i:i + int(.62 * R)], 'low', 900, 2); x = fade(x * np.linspace(.1, 1, len(x))[:, None] ** 1.5, .01, .05); b.put('fx', norm(x), at(152), -13)   # behind the door: the hand layer switched on
    # ---- things touched
    tap, click, lock = norm(fx(2585, 0, .3)), norm(fx(2582, 0, .5)), norm(fx(2858))
    for j, f in enumerate(n8): b.put('fx', pan(filt(pitch(tap, 3 + j), 'high', 900), (-1) ** j * .3), at(f), -8)
    b.put('fx', click, at(76), -9); b.put('fx', pitch(tap, -7), at(76), -9)            # the Brush key
    b.put('fx', norm(fx(1489)), at(94), -12, peak=.71)                              # the stroke
    b.put('fx', lock, at(130.6), -9, peak=.22); b.put('fx', pitch(tap, -9), at(130.6), -8)      # Add image
    b.put('fx', click, at(152), -10)
    # ---- apart
    b.put('fx', norm(fx(1492)), at(161), -8, peak=1.07); b.put('fx', fade(filt(norm(fx(1143, .53)), 'high', 45), .004, .1), 11 * BEAT, -6, peak=.012); b.put('fx', hz(norm(fx(563))), 11 * BEAT, -1, peak=.155)
    for j, f in enumerate((163, 165.5, 168, 170.5, 173)): b.put('fx', pan(pitch(lock, 2 + 1.5 * j), (-.6, .5, -.3, .6, 0)[j]), at(f), -11, peak=.22 / 2 ** ((2 + 1.5 * j) / 12))
    b.put('fx', norm(fx(677, 0, 3.)), at(163), -16)
    b.put('fx', filt(norm(fx(790)), 'high', 160), at(203), -10, peak=2.555)
    b.put('fx', click, at(200), -5); b.put('fx', pitch(tap, -10), at(200), -4)     # Play
    x = fx(677, .05, 1.2)[::-1]; b.put('fx', fade(norm(x) * (np.linspace(0, 1, len(x)) ** 3)[:, None], .01, .004), at(217.8), -10, peak=len(x) / R)
    # ---- the drop, the hand, the slam
    b.put('low', norm(fx(563)), DROP, -14, peak=.155); b.put('low', fade(norm(fx(1143, .53)), .004, .1), DROP, -8, peak=.012); b.put('fx', hz(norm(fx(563))), DROP, 4, peak=.155)
    b.put('fx', norm(fx(1492)), DROP - .02, -7, peak=1.07)
    b.put('fx', norm(fx(169)), 19 * BEAT, -15, peak=.78); b.put('low', norm(fx(563)), 19 * BEAT, -14, peak=.155); b.put('fx', hz(norm(fx(563))), 19 * BEAT, 2, peak=.155); b.put('fx', norm(fx(677, 0, 2.5)), 19 * BEAT, -15)
    b.put('fx', norm(fx(2636)), at(363), -11, peak=.72); b.put('fx', norm(fx(1492)), at(362.5), -6, peak=1.07)
    for f, g, s in ((360, -14, 3), (361.5, -13, 1), (363, -2, -3)): b.put('fx', pitch(lock, s), at(f), g, peak=.22 / 2 ** (s / 12))
    b.put('low', norm(fx(563)), 25 * BEAT, -20, peak=.155); b.put('low', fade(norm(fx(1143, .53)), .004, .1), 25 * BEAT, -14, peak=.012); b.put('fx', hz(norm(fx(563))), 25 * BEAT, 4, peak=.155); b.put('fx', norm(fx(677, 0, 3.)), 25 * BEAT, -12)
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
    for n, s, e in (('line', 0, 44), ('density', 44, 73), ('brush', 73, 116), ('add', 116, 145), ('layers', 145, 160), ('explode', 160, 189), ('play', 189, 203), ('gap', 203, 218), ('draw', 218, 276), ('hand', 276, 334), ('snap', 334, 363), ('card', 363, 450)): print(f'{n:10}', *(f'{k(v[int(at(s) * R):int(at(e) * R)] * db(g)):7.1f}' for v in b.values()))
    if a.stems:
        os.makedirs(a.stems, exist_ok=True)
        for n, v in b.items(): wavfile.write(f'{a.stems}/{n}.wav', R, (np.clip(v * db(g), -1, 1) * 32767).astype(np.int16))
