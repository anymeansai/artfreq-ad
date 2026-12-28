"""The sound of the third cut's opening: the drop, and ArtFreq playing its words over it.   python3 mix.py <prepared song.wav> <takes> <out.wav>"""
import os, sys
import numpy as np, soundfile as sf, pyloudnorm as pl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import mix as m
SR = m.SR; m.AT = 16; m.T0 = T0 = 222 * 1600; m.N = N = 111 * 1600; g = m.g; song, d, out = sys.argv[1:4]
y = sf.read(song, dtype='float32')[0][T0:T0 + N]; art = m.part(d, 'c-open', 0, 8.2)
from scipy.signal import butter, sosfilt
b = butter(4, (800, 8000), 'band', fs=SR, output='sos'); db = lambda v: round(10 * np.log10((sosfilt(b, v, axis=0) ** 2).mean() + 1e-12), 1); print('0.8-8 kHz: song', db(y), 'ArtFreq', db(art))
art *= g(float(os.environ.get('ART', -5))); m.h.B, m.h.N = m.B, N; x = m.h.shelf(y + art, 100, -3)
for _ in range(3): x = m.h.limiter(x * g(-14 - pl.Meter(SR).integrated_loudness(x)), g(-2.5))
x[:96] *= np.linspace(0, 1, 96)[:, None]; q = int(.08 * SR); x[-q:] *= np.linspace(1, 0, q)[:, None] ** .5; print('LUFS', round(pl.Meter(SR).integrated_loudness(x), 2), 'peak', round(20 * np.log10(abs(x).max()), 2)); sf.write(out, x, SR, subtype='PCM_24')
