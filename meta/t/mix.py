"""The sound of the third ad.   python3 mix.py <whole song.wav, 48 kHz> <takes> <keys 2531.wav> <out dir>
What is heard is what is on screen: where ArtFreq FX is shown the song runs through it, elsewhere ArtFreq's own sound is added to the song. One straight stretch of "Rising Forest", from its first drop.
Only levels, 3 dB less bass and one limiter."""
import json, os, sys
import numpy as np, soundfile as sf, pyloudnorm as pl
from scipy.signal import butter, sosfilt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/..')
import mix_h as m
SR, FR, SONG, FRAMES = 48000, 1600, 464, 1880; m.B = B = 60 / 124; m.N = N = FRAMES * FR; OFF = round(.0014 * SR) + round(32 * B * SR) - SONG * FR          # the first beat, in the ad
at = lambda b: max(0, round(b * B * SR) + OFF); g = lambda v: 10 ** (v / 20); song, d, keys, out = sys.argv[1:5]; y = sf.read(song, dtype='float32')[0][SONG * FR:SONG * FR + N] * .6; t = ((np.arange(N) - OFF) / SR / B)[:, None]


def take(n, a, b, db=0., later=0, soft=.004):
    """what take n put out between the ad's beats a and b; later: filmed on the song so many beats later. The file begins at the script's 'start'; ArtFreq FX is let run three pictures (its latency) before that"""
    x = sf.read(f'{d}/{n}-ad.wav', dtype='float32')[0]; j = json.load(open(f'{d}/{n}.json')); k = (SONG + j['marks']['ad0'] - (3 if os.path.exists(f'{d}/{n}-input.wav') else 0)) * FR + round(later * B * SR); i, j = at(a) if a else 0, min(N, at(b)); r = np.zeros((N, 2), np.float32); s = x[k + i:k + j]; f = round(soft * SR); e = np.ones(len(s), np.float32)
    if a: e[:f] = np.linspace(0, 1, f)
    e[-f:] = np.linspace(1, 0, f); r[i:i + len(s)] = s * e[:, None] * g(db); return r


THROUGH = [('t-open', 0, 8, 0), ('t-cut', 64, 72, 0), ('t-cuts', 72, 84, 0), ('t-modes', 84, 100, 4), ('t-depth', 100, 108, 4), ('t-name', 108, 130, 0)]
ADDED = [('t-image', 8, 20, -5.), ('t-claws', 20, 32, -4.5), ('t-density', 32, 40, -7.), ('t-contrast', 40, 48, -8.), ('t-text', 48, 58, -7.), ('t-level', 58, 64, -4.), ('t-logo', 108, 130, -5.)]
TYPED = [(51.03 + .3 * i, 0) for i in range(11)]                        # WAIT, Enter, FOR IT
if __name__ == '__main__':
    k = np.clip((t - 8) * B / .004 + .5, 0, 1) * np.clip((64 - t) * B / .004 + .5, 0, 1); base = y * k + sum(take(n, a, b, 0, l) for n, a, b, l in THROUGH); art = sum(take(*v) for v in ADDED)
    band = butter(4, (800, 8000), 'band', fs=SR, output='sos'); db = lambda v: round(10 * np.log10((v ** 2).mean() + 1e-12), 1); p, q = sosfilt(band, base, axis=0), sosfilt(band, art, axis=0)
    for n, a, b, l in THROUGH:                                          # does what comes out of ArtFreq FX sit on the song?
        i, j = at(a + .5), at(min(b, a + 6)); u, v = (np.concatenate([w[i:j, 0], np.zeros(9600, np.float32)]) for w in (y, base)); c = np.fft.irfft(np.fft.rfft(v) * np.conj(np.fft.rfft(u))); lag = int(np.argmax(c)); print(n, 'late by', lag if lag < len(c) / 2 else lag - len(c), 'samples')
    print('song/ArtFreq 0.8-8 kHz, every 2 beats:', ' '.join(f'{a}:{db(p[at(a):at(a + 2)])}/{db(q[at(a):at(a + 2)])}' for a in range(0, 128, 2)))
    x = base + art + m.keys(keys, -36, TYPED); x = m.shelf(x, 100, -3); z = np.clip((129.5 - t) / 1.4, 0, 1) ** 1.5; x = (x * z).astype(np.float32)          # the drop ends on beat 128; what follows fades
    for _ in range(3): x = m.limiter(x * g(-14 - pl.Meter(SR).integrated_loudness(x)), g(-2.5))
    x[:96] *= np.linspace(0, 1, 96)[:, None]; print('LUFS', round(pl.Meter(SR).integrated_loudness(x), 2), 'peak', round(20 * np.log10(abs(x).max()), 2), 'loudness, every 4 beats:', ' '.join(str(db(x[at(a):at(a + 4)])) for a in range(0, 128, 4))); sf.write(f'{out}/mix.wav', x, SR, subtype='PCM_24')
