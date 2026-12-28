"""The sound of the two ads.   python3 mix.py <song.wav> <takes> <keys 2531.wav> <out dir>
What is heard is what is on screen: in the first shot and from beat 24 the song runs through ArtFreq FX, in between ArtFreq's own sound is added to it.
Between beats 36 and 40 of the ad come the dials: beats 44 to 60 of the song once more (60 to 64 sounds like 44 to 48, so nobody hears a seam), with what the four dial takes played. Only levels, 3 dB less bass and one limiter."""
import json, os, sys
import numpy as np, soundfile as sf, pyloudnorm as pl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import mix_h as m
m.N = 747 * m.FR; SR, B, N, beats, take = m.SR, m.B, m.N, m.beats, m.take; g = lambda v: 10 ** (v / 20)
TAG, TYPE, FACE, PICS, LOGO = 1., -5., 1., -1., -3.
song, d, keys, out = sys.argv[1:5]; y = sf.read(song, dtype='float32')[0][beats(m.AT):beats(m.AT) + N]; t = (np.arange(N) / SR / B)[:, None]; step = lambda b: np.clip((t - b) / .012 + .5, 0, 1)
from scipy.signal import butter, sosfilt
band = butter(4, (800, 8000), 'band', fs=SR, output='sos'); db = lambda v: round(10 * np.log10((v ** 2).mean() + 1e-12), 1); DIAL = -1.; HEY = [(16.1 + .28 * i, -2) for i in range(3)]
for ad in ('tag', 'face'):
    base = y * step(5) * (1 - step(24)) + take(d, 'o-' + ad, 24, 0, 5, .003) + take(d, 'i-cut', 24, 0, 41) * step(24) * (1 - step(40)) + take(d, 'e-name', 24, 39, 57) * step(40); rise = g(TYPE + (TAG - TYPE) * np.clip((t - 11.9) / .1, 0, 1)) if ad == 'tag' else g(FACE)
    art = take(d, 'i-tag' if ad == 'tag' else 'j-face', 24, 5, 12) * rise + take(d, 'd-' + ('face' if ad == 'tag' else 'tag'), 24, 12, 16) * g(FACE if ad == 'tag' else TAG) + take(d, 'j-pics', 24, 16, 24) * g(PICS) + take(d, 'j-play', 24, 36, 40) * g(TAG) + take(d, 'e-logo', 24, 40, 57) * g(LOGO)
    P, Q = sosfilt(band, base, axis=0), sosfilt(band, art, axis=0); print(ad, 'song/ArtFreq 0.8-8 kHz:', ' '.join(f'{a}:{db(P[beats(a):beats(a + 2)])}/{db(Q[beats(a):beats(a + 2)])}' for a in range(0, 56, 2)))
    b2 = y * (1 - step(32)) + take(d, 'k-depth', 24, 32, 36.1); a2 = sum(take(d, n, 24 - (-json.load(open(f'{d}/{n}.json'))['marks']['ad0'] - 160) * 3 / 40, a, a + 4) * g(v) for n, a, v in (('k-contrast', 20, DIAL), ('k-density', 24, DIAL), ('k-level', 28, DIAL + 3))); P, Q = sosfilt(band, b2, axis=0), sosfilt(band, a2, axis=0)
    ad == 'tag' and print('dials:', ' '.join(f'{a}:{db(P[beats(a):beats(a + 2)])}/{db(Q[beats(a):beats(a + 2)])}' for a in range(20, 36, 2)))
    x = base + art + m.keys(keys, -31, (m.KEYS if ad == 'tag' else []) + HEY + m.CUTS); x = m.shelf(x, 100, -3)
    z = m.shelf(b2 + a2, 100, -3); i, j, k = beats(20), beats(36), 192; f = np.linspace(0, 1, k)[:, None]          # both joins on a beat, over the 4 ms before it
    x = np.concatenate([x[:j - k], x[j - k:j] * (1 - f) + z[i - k:i] * f, z[i:j - k], z[j - k:j] * (1 - f) + x[j - k:j] * f, x[j:]])[:960 * m.FR]
    for _ in range(3): x = m.limiter(x * g(-14 - pl.Meter(SR).integrated_loudness(x)), g(-2.5))
    x[:96] *= np.linspace(0, 1, 96)[:, None]; print('LUFS', round(pl.Meter(SR).integrated_loudness(x), 2), 'peak', round(20 * np.log10(abs(x).max()), 2)); sf.write(f'{out}/mix-{ad}.wav', x, SR, subtype='PCM_24')
