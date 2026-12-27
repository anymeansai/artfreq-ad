"""The sound of Ad H.   python3 mix_h.py <song.wav> <takes dir> <out.wav> [level of ArtFreq in dB]
The song goes through ArtFreq FX for the whole ad except while ArtFreq plays its picture (beats 48 to 56: the song as it is).
Nothing is done to what the plug-ins put out but level, and one limiter over the sum."""
import sys
import numpy as np, soundfile as sf
SR, B, FR = 48000, 60 / 135, 1600
N = 640 * FR; AT = 320 * FR                                             # the ad starts 24 beats into the prepared song


START = {'h-fx': 160, 'h-face': 520}                                   # "start" in the takes' scripts: picture 0 of their -ad.wav on the song's clock


def take(d, n):
    """a take's sound, from the ad's first picture on"""
    x = sf.read(f'{d}/{n}-ad.wav', dtype='float32')[0]; out = np.zeros((N, 2), np.float32); k = (START[n] - 320) * FR; a = max(0, k); m = min(N - a, len(x) - (a - k)); out[a:a + m] = x[a - k:a - k + m]; return out


KEYS = (12, 13, 14, 15)                                              # the four letters of MAYA, a beat each


def keys(path, db):
    """a computer key under every letter that is typed (Mixkit 2531): the one thing in the mix that is neither the song nor a plug-in"""
    x = sf.read(path, dtype='float32')[0]; out = np.zeros((N, 2), np.float32)
    for b, t in zip(KEYS, (.695, 1.175, 1.975, 3.175)):                  # four single keys of the recording
        a = int(t * SR); q = x[a:a + int(.13 * SR)].copy(); q[:48] *= np.linspace(0, 1, 48)[:, None]; q[-2400:] *= np.linspace(1, 0, 2400)[:, None]; k = int(b * B * SR) - 480; out[k:k + len(q)] += q * 10 ** (db / 20) / np.abs(q).max()
    return out


def gate(a, b, soft=.012):
    t = np.arange(N) / SR / B; return np.clip((t - a) / soft / 2.25 + .5, 0, 1) * np.clip((b - t) / soft / 2.25 + .5, 0, 1)


def limiter(x, top):
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    from scipy.signal import resample_poly
    p = np.abs(resample_poly(x, 4, 1, axis=0)).max(1); p = p[:len(p) // 4 * 4].reshape(-1, 4).max(1); g = np.minimum(1, top / np.maximum(p, 1e-9)); n = 288
    g = uniform_filter1d(minimum_filter1d(g, 2 * n + 1), n); return x * g[:, None]


if __name__ == '__main__':
    song = sf.read(sys.argv[1], dtype='float32')[0][AT:AT + N]; d = sys.argv[2]; fx, art = take(d, 'h-fx'), take(d, 'h-face'); lvl = float(sys.argv[4]) if len(sys.argv) > 4 else 0.
    pic = gate(24, 32)[:, None]; k = int(4 * B * SR); again = np.zeros_like(art); again[k:] = art[:-k]          # the same pass once more, a bar later, for the 3D face
    art = (art * gate(24, 28)[:, None] + again * gate(28, 32)[:, None]) * 10 ** (lvl / 20)
    x = fx * (1 - pic) + song * pic + art
    if len(sys.argv) > 5: x = x + keys(sys.argv[5], -14)
    db = lambda v: 10 * np.log10((v ** 2).mean() + 1e-12); s = lambda a, b: slice(int(a * B * SR), int(b * B * SR)); hi = lambda v: np.diff(v, axis=0)
    print('ArtFreq while it plays', round(db(art[s(24.4, 26.2)]), 1), 'song there', round(db(song[s(24.4, 26.2)]), 1), 'fx lag check', round(float(np.corrcoef(fx[s(4.6, 8)].mean(1), song[s(4.6, 8)].mean(1))[0, 1]), 3))
    import pyloudnorm as pl
    for _ in range(3): x = limiter(x * 10 ** ((-14 - pl.Meter(SR).integrated_loudness(x)) / 20), 10 ** (-1.4 / 20))
    x[:96] *= np.linspace(0, 1, 96)[:, None]; print('LUFS', pl.Meter(SR).integrated_loudness(x), 'peak', abs(x).max()); sf.write(sys.argv[3], x, SR, subtype='PCM_24')
