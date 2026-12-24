"""The sound of the demo: the song, and ArtFreq exactly as it leaves the plug-in.

    python3 mix_g.py <song.wav, from the ad's first picture on> <takes dir> <out.wav>

ArtFreq's takes are laid over the song on the song's clock, louder or softer, nothing else: no effects, no tuning.
From beat 48 the song itself runs through ArtFreq FX (g-fx, g-live), and what is heard is the plug-in's output."""
import argparse
import os
import sys
import numpy as np
from scipy.io import wavfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../hero/tools')
from mix import R, limit, loud, db                                  # noqa: E402
B = 60 / 122 * R; N = int(round(int(80 * 60 / 122 * 30 + 1e-6) / 30 * R)); T = np.arange(N) / B
curve = lambda *p: np.interp(T, *zip(*p))[:, None]
START = {'g-draw': 0, 'g-type': 170, 'g-drop': 330, 'g-fx': 472, 'g-live': 472}


def put(d, name):
    r, x = wavfile.read(f'{d}/{name}-ad.wav'); assert r == R; y = np.zeros((N, 2), np.float64); a = START[name] * R // 30; k = min(len(x), N - a); y[a:a + k] = x[:k]; return y


def build(song, d):
    r, s = wavfile.read(song); assert r == R; s = s[:N].astype(np.float64); h = lambda a, b, e=.03: curve((0, float(a == 0)), (max(a - e, 1e-6), float(a == 0)), (max(a, 2e-6), 1), (b - e, 1), (b, 0), (81, 0))
    fx = h(48, 64); live = curve((0, 0), (63.97, 0), (64, 1), (81, 1)); b = {}
    b['song'] = s * (1 - fx - live) + put(d, 'g-fx') * fx + put(d, 'g-live') * live
    b['draw'] = put(d, 'g-draw') * h(0, 12) * db(1.5) * curve((0, 1), (3.9, 1), (4.2, db(1.5)), (81, 1.2))
    b['type'] = put(d, 'g-type') * h(12, 28) * curve((0, db(-9)), (15.9, db(-9)), (16, db(-4.5)), (19.8, db(-4.5)), (20.5, db(-3)), (27, db(-3.5)), (81, 1))
    b['drop'] = put(d, 'g-drop') * h(28, 48) * curve((0, db(-3)), (32, db(-3)), (40, db(-2.5)), (46, db(-.5)), (48, db(-.5)), (81, 1))
    out = curve((0, 1), (79, 1), (79.95, 0), (81, 0)); return {k: v * out for k, v in b.items()}


if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(k) for k in ('song', 'takes', 'out')]; p.add_argument('--lufs', type=float, default=-14.); a = p.parse_args(); b = build(a.song, a.takes); x = sum(b.values()); g = 0.
    for _ in range(4): g += a.lufs - loud(limit(x * db(g)))[0]
    y = limit(x * db(g)); i, lra, tp = loud(y); print(f'{i} LUFS, range {lra}, true peak {tp} dBTP, gain {g:.1f}'); wavfile.write(a.out, R, (np.clip(y, -1, 1) * 32767).astype(np.int16)); k = lambda v: 20 * np.log10(np.sqrt(np.mean(v ** 2)) + 1e-9)
    print('beats ', *(f'{n:>7}' for n in b), '    all', ' limiter')
    for q in range(0, 80, 4): c = slice(int(q * B), int((q + 4) * B)); print(f'{q:3}-{q + 4:<3}', *(f'{k(v[c]) + g:7.1f}' for v in b.values()), f'{k(y[c]):7.1f}', f'{k(y[c]) - k(x[c] * db(g)):8.1f}')
