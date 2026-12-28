"""The sound of Ad 1.   python3 mix.py <prepared song.wav> <takes dir> <keys 2531.wav> <out.wav>
The song, what ArtFreq puts out (only its level is changed), a computer key under every typed letter; on the end card the song goes through ArtFreq FX."""
import os, sys
import numpy as np, soundfile as sf, pyloudnorm as pl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import mix_h as h
SR = 48000; B = 60 / 130; N = 581 * 1600; T0 = 221 * 1600; AT = 16; b = lambda v: round(v * B * SR); ab = lambda v: max(0, b(AT + v) - T0); g = lambda v: 10 ** (v / 20)                  # b, ab: a beat's sample in the song, in the ad
TYPED = (.4, .9, 1.4, 1.8, 2.2, 2.6, 3.0)                              # beats of the ad
PARTS = (('a-type', -1, 17, 0), ('a-smile', 17, 23, 0), ('a-logo', 23, 32, -1), ('a-end', 32, 43, -1))      # take, from and to which beat of the ad, dB


def part(d, n, a, z, fade=.006):
    x = sf.read(f'{d}/{n}-ad.wav', dtype='float32')[0]; i, j = ab(a), min(N, ab(z)); q = x[T0 + i:T0 + j]; out = np.zeros((N, 2), np.float32); f = int(fade * SR); w = np.ones(len(q), np.float32); w[:f] = np.linspace(0, 1, f); w[-f:] = np.linspace(1, 0, f); out[i:i + len(q)] = q * w[:, None]; return out


if __name__ == '__main__':
    song, d, keys, out = sys.argv[1:5]; y = sf.read(song, dtype='float32')[0][T0:T0 + N]; t = (np.arange(N) + T0) / SR / B - AT; k = np.clip((t - 32) / .012 + .5, 0, 1)[:, None]
    base = y * (1 - k) + part(d, 'a-cut', 32, 43, .001) * k; art = sum(part(d, n, a, z) * g(v) for n, a, z, v in PARTS)
    from scipy.signal import butter, sosfilt
    band = butter(4, (800, 8000), 'band', fs=SR, output='sos'); db = lambda v: round(10 * np.log10((v ** 2).mean() + 1e-12), 1); P, Q = sosfilt(band, base, axis=0), sosfilt(band, art, axis=0)
    print('beat: song/ArtFreq dB, whole | 0.8-8 kHz'); [print(f'{a:3d}: {db(base[ab(a):ab(a+2)])}/{db(art[ab(a):ab(a+2)])} | {db(P[ab(a):ab(a+2)])}/{db(Q[ab(a):ab(a+2)])}') for a in range(0, 42, 2)]
    h.B, h.N = B, N; x = base + art + h.keys(keys, -28, [(v + .018 / B, 0) for v in TYPED]); x = h.shelf(x, 100, -3)
    for _ in range(3): x = h.limiter(x * g(-14 - pl.Meter(SR).integrated_loudness(x)), g(-2.5))
    x[:96] *= np.linspace(0, 1, 96)[:, None]; e = int(.25 * SR); x[-e:] *= np.linspace(1, 0, e)[:, None] ** .5; print('LUFS', round(pl.Meter(SR).integrated_loudness(x), 2), 'peak', round(20 * np.log10(abs(x).max()), 2)); sf.write(out, x, SR, subtype='PCM_24')
