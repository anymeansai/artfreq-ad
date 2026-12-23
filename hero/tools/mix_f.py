"""The sound of Ad F: a song through ArtFreq FX, and ArtFreq on its own.

    python3 mix_f.py <recordings> <sfx dir> <out.wav>

recordings  f-hook-song.wav, f-carve-song.wav   the track as it leaves ArtFreq FX (tools/adreel --takes f-carve): nothing is
            carved or added here, the gap in the music and the face in it are the plug-in's own output
            f-line.wav, f-face.wav              ArtFreq playing the painted line and the picture (--takes f-main)
sfx         <id>.wav from Mixkit, see sounds.md"""
import argparse
import numpy as np
from scipy.signal import butter, sosfilt
import mix
from mix import R, BEAT, load, filt, hz, fade, pitch, pan, room, loud, limit, db
N = int(929 / 30 * R); mix.N = N; T = np.arange(N) / R; mix.T = T
def curve(pts): f, v = zip(*pts); return np.interp(T / BEAT, f, v)[:, None]      # in beats


def sweep(x, pts):
    """Low-pass whose corner follows (beat, Hz) points: a few fixed filters, crossfaded."""
    f = np.geomspace(300, 18000, 9); c = np.interp(T / BEAT, [p[0] for p in pts], np.log([p[1] for p in pts])); k = np.clip((c - np.log(f[0])) / np.log(f[1] / f[0]), 0, len(f) - 1); y = np.zeros_like(x)
    for i, h in enumerate(f):
        w = np.clip(1 - np.abs(k - i), 0, 1)[:, None]
        if w.any(): y += (x if i == len(f) - 1 else filt(x, 'low', h, 2)) * w
    return y


def build(d, sfx):
    b = mix.Bus(); norm = lambda x: x / np.abs(x).max(); fx = lambda i, a=0, t=None: load(f'{sfx}/{i}.wav', a, t); at = lambda q: q * BEAT
    hook, song = load(f'{d}/f-hook-song.wav')[:N], load(f'{d}/f-carve-song.wav')[:N]; hook = np.pad(hook, ((0, N - len(hook)), (0, 0))); song = np.pad(song, ((0, N - len(song)), (0, 0)))
    g = curve([(0, 1), (7.96, 1), (8.0, 0), (64, 0)]); a = hook * g; tail = room(hook * curve([(0, 0), (7.0, 0), (7.2, 1), (7.96, 1), (8, 0), (64, 0)]), 1.6)
    s = sweep(song, [(0, 300), (8, 700), (15, 1100), (16, 900), (18.4, 900), (18.8, 600), (21.2, 600), (21.6, 1200), (23, 2200), (24.2, 18000), (53, 18000), (55.4, 700), (55.9, 700), (56, 18000), (64, 18000)])
    s = s * curve([(0, 0), (7.98, 0), (8.02, 1.35), (15.5, 1.45), (16.0, 1.25), (23.5, 1.6), (24.2, 1.35), (31.4, 1.45), (31.75, .35), (31.98, .25), (32.0, 1), (55.4, .9), (55.95, .6), (56, 1), (62.3, 1), (63.9, 0), (64, 0)])
    b['music'] = a + s + tail * .55
    # ---- ArtFreq alone: two pictures of silence before each pass
    line, face = load(f'{d}/f-line.wav')[int(2 / 30 * R):], load(f'{d}/f-face.wav')[int(2 / 30 * R):]; n8 = int(8 * BEAT * R)
    x = fade(line[:n8], .004, .05); low = pitch(line, -12)[:n8] * .35; e = np.interp(np.arange(n8) / R / BEAT, [0, 4, 8], [1.1, .9, .72])[:, None] * (.75 + .25 * np.exp(-((np.arange(n8) / R / BEAT) % 1) / .35))[:, None]; b.put('art', norm(x + low) * e, at(8), -10.5)
    y = filt(filt(face[:n8], 'high', 180), 'low', 6000, 1); b.put('art', norm(y), at(16), -6.5)
    b['art'] = b['art'] + room(b['art'], 1.9) * .45
    # ---- what is touched, falls and lands
    tap, click, lock = norm(fx(2585, 0, .3)), norm(fx(2582, 0, .5)), norm(fx(2858)); boom, thud, sw = norm(fx(563)), fade(norm(fx(1143, .53)), .004, .1), norm(fx(1492))
    b.put('fx', hz(boom), 0, -4, peak=.155); b.put('fx', norm(fx(1489)), at(8.2), -13, peak=.71)
    for q, g in ((16, 0), (32, 2)): b.put('fx', sw, at(q) - .03, -9 + g, peak=1.07)
    b.put('fx', lock, at(16), -7, peak=.22); b.put('fx', pitch(tap, -9), at(16), -6)
    x = fx(677, .05, 1.2)[::-1]; b.put('fx', fade(norm(x) * (np.linspace(0, 1, len(x)) ** 3)[:, None], .01, .004), at(32) - .01, -11, peak=len(x) / R)
    b.put('low', boom, at(32), -13, peak=.155); b.put('low', thud, at(32), -8, peak=.012); b.put('fx', hz(boom), at(32), 2, peak=.155); b.put('fx', norm(fx(677, 0, 3.)), at(32), -15)
    b.put('fx', click, at(39.72), -5); b.put('fx', pitch(tap, -7), at(39.72), -6); b.put('fx', pitch(lock, -2), at(40.3), -10, peak=.22)
    b.put('fx', norm(fx(2636)), at(56), -12, peak=.72); b.put('fx', sw, at(56) - .02, -9, peak=1.07); b.put('fx', pitch(lock, -3), at(56), -4, peak=.26); b.put('low', boom, at(56), -16, peak=.155); b.put('fx', hz(boom), at(56), 1, peak=.155); b.put('fx', norm(fx(677, 0, 3.)), at(56), -16)
    b['fx'] = b['fx'] + room(b['fx'], 1.0) * .22; b['low'] = filt(b['low'], 'high', 32); end = curve([(0, 1), (62.6, 1), (63.95, 0), (64, 0)]); return {k: v * end for k, v in b.items()}


if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(k) for k in ('rec', 'sfx', 'out')]; p.add_argument('--lufs', type=float, default=-14.); a = p.parse_args()
    from scipy.io import wavfile
    b = build(a.rec, a.sfx); x = sum(b.values()); g = 0.
    for _ in range(4): i, lra, tp = loud(limit(x * db(g))); g += a.lufs - i
    y = limit(x * db(g)); i, lra, tp = loud(y); print(f'{i} LUFS, range {lra}, true peak {tp} dBTP, gain {g:.1f}'); wavfile.write(a.out, R, (np.clip(y, -1, 1) * 32767).astype(np.int16)); k = lambda v: 20 * np.log10(np.sqrt(np.mean(v ** 2)) + 1e-9)
    print('beats   ', *(f'{n:>7}' for n in b), '    all')
    for s, e in ((0, 8), (8, 12), (12, 16), (16, 18.6), (18.6, 21.4), (21.4, 24), (24, 28), (28, 31.5), (32, 34.8), (34.8, 37.2), (37.2, 40), (40, 42.8), (42.8, 45.2), (45.2, 48), (48, 54), (56, 62), (62, 64)): q = slice(int(s * BEAT * R), int(e * BEAT * R)); print(f'{s:4}-{e:<5}', *(f'{k(v[q]) + g:7.1f}' for v in b.values()), f'{k(y[q]):7.1f}')
