"""The sound of the second cut.   python3 mix.py <prepared song.wav> <takes> <keys 2531.wav> <out.wav>
Beats 12 to 16 are ArtFreq nearly alone (the song's own quiet lead-in, turned down), then the drop."""
import os, sys
import numpy as np, soundfile as sf, pyloudnorm as pl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import mix as m
SR = m.SR; m.AT = 12; m.T0 = 166 * 1600; m.N = N = 540 * 1600; T0 = m.T0; g = m.g
TYPED = (8.0, 8.35, 8.7, 9.05, 9.4, 9.75, 10.1, 10.45)
PARTS = (('b-hook', -1, 4, 1), ('b-hook', 4, 8, 1), ('b-type', 8, 21, 0), ('b-logo', 21, 28, -1), ('b-end', 28, 40, -1))
song, d, keys, out = sys.argv[1:5]; y = sf.read(song, dtype='float32')[0][T0:T0 + N]; t = (np.arange(N) + T0) / SR / m.B; k = np.clip((t - 40) / .012 + .5, 0, 1)[:, None]; lead = g(-9 + 9 * np.clip((t - 14) / 2, 0, 1))[:, None]
base = y * lead * (1 - k) + m.part(d, 'b-cut', 28, 40, .001) * k; art = sum(m.part(d, n, a, z) * g(v) for n, a, z, v in PARTS); db = lambda v: round(10 * np.log10((v ** 2).mean() + 1e-12), 1)
from scipy.signal import butter, sosfilt
band = butter(4, (800, 8000), 'band', fs=SR, output='sos'); P, Q = sosfilt(band, base, axis=0), sosfilt(band, art, axis=0); ab = m.ab; print('beat: song/ArtFreq, 0.8-8 kHz', [(a + 12, db(P[ab(a):ab(a + 2)]), db(Q[ab(a):ab(a + 2)])) for a in range(0, 38, 2)])
m.h.B, m.h.N = m.B, N; x = base + art + m.h.keys(keys, -28, [(v + .018 / m.B, 0) for v in TYPED]); x = m.h.shelf(x, 100, -3)
for _ in range(3): x = m.h.limiter(x * g(-14 - pl.Meter(SR).integrated_loudness(x)), g(-2.5))
x[:96] *= np.linspace(0, 1, 96)[:, None]; q = int(.25 * SR); x[-q:] *= np.linspace(1, 0, q)[:, None] ** .5; print('LUFS', round(pl.Meter(SR).integrated_loudness(x), 2), 'peak', round(20 * np.log10(abs(x).max()), 2)); sf.write(out, x, SR, subtype='PCM_24')
