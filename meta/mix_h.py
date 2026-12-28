"""The sound of the two Meta ads.   python3 mix_h.py <song.wav> <takes dir> <out dir> [keys.wav]
Writes mix-tag.wav and mix-face.wav, and with --beats the finished beat that the spectrogram program opens and plays in the first shot and near the end.
ArtFreq is an instrument, so its sound is simply added to the song; from beat 24 to 34 and from 40 on (the end card, where its window runs) the song goes through ArtFreq FX.
Nothing is done to what the plug-ins put out but level; over the sum lie 3 dB less bass and one limiter."""
import sys
import numpy as np, soundfile as sf
SR, B, FR = 48000, 60 / 135, 1600
N = 640 * FR; AT = 24                                                   # the ad starts 24 beats into the prepared song
START = 160 * FR                                                        # "start" in the takes' scripts: where their -ad.wav begins on the song's clock
TAG, TYPE, FACE, PICS = 1., -5., 1., -1.                                   # dB over what ArtFreq puts out at its default level; TYPE: the big half-typed letters, or they are louder than the drop after them
EARLY = 3                                                               # the face stands in the second half of ArtFreq's two bars; in the first shot they begin 3 beats earlier, so that it is heard at once


def beats(b): return round(b * B * SR)


def take(d, n, at, a, b, soft=.006):
    """what take n sounds like at the song's beats (at + a) to (at + b), laid at the ad's beats a to b"""
    x = sf.read(f'{d}/{n}-ad.wav', dtype='float32')[0]; out = np.zeros((N, 2), np.float32); i, j = max(0, beats(a)), min(N, beats(b)); k = beats(at) - START; q = x[max(0, i + k):j + k]; m = len(q); f = round(soft * SR); e = np.ones(m, np.float32)
    if a > 0: e[:f] = np.linspace(0, 1, f)
    e[-f:] = np.linspace(1, 0, f) if b < 48 else 1; out[i:i + m] = q * e[:, None]; return out


KEYS = [(6 + .28 * i, 0) for i in range(11)]                                # beat of the ad, dB: PROD BY, Enter, YOU
CUTS = [((p + 3) * 3 / 40, -8) for p in (350, 353, 355, 358, 361, 364, 366, 369, 372, 375, 378)]          # the tag again, in ArtFreq FX (its pictures come 3 later, see edit_h.Film.FX); quieter, or they cover what is cut out
HEY = [(p * 3 / 40, -2) for p in (228, 231, 235)]
HITS = (4.17, 5.61, 8.20, .695, 1.175, 1.975, 3.175)                    # seconds of single keys in the recording


def keys(path, db, which):
    """a computer key under every letter that is typed (Mixkit 2531): the one thing in the mix that is neither the song nor a plug-in"""
    from scipy.signal import butter, sosfilt
    x = sf.read(path, dtype='float32')[0]; x = x if x.ndim == 2 else np.stack([x, x], 1); out = np.zeros((N, 2), np.float32); band = butter(2, (1000, 8000), 'band', fs=SR, output='sos')
    for i, (b, more) in enumerate(which):
        a = int(HITS[i * 3 % 7] * SR); near = np.abs(x[a:a + int(.12 * SR)]).max(1); a += max(0, int(np.argmax(near > .25 * near.max())) - 240); q = x[a:a + int(.075 * SR)].copy(); q[:48] *= np.linspace(0, 1, 48)[:, None]; q[-1600:] *= np.linspace(1, 0, 1600)[:, None]
        q *= 10 ** ((db + more) / 20) / np.sqrt((sosfilt(band, q, axis=0) ** 2).mean() + 1e-12); top = 10 ** (-9 / 20); q = np.tanh(q / top) * top; k = beats(b) - 240; out[k:k + len(q)] += q          # equally loud where a phone plays them
    return out


def shelf(x, f, db):
    """a low shelf (Bristow-Johnson), for phones: they play no bass, but it takes up the room under the limiter"""
    from scipy.signal import lfilter
    A = 10 ** (db / 40); w = 2 * np.pi * f / SR; c, al, r = np.cos(w), np.sin(w) / 2 * 2 ** .5, 2 * A ** .5 * np.sin(w) / 2 * 2 ** .5
    b = [A * ((A + 1) - (A - 1) * c + r), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - r)]; a = [(A + 1) + (A - 1) * c + r, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - r]
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0).astype(np.float32)


def limiter(x, top):
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    from scipy.signal import resample_poly
    p = np.abs(resample_poly(x, 4, 1, axis=0)).max(1); p = p[:len(p) // 4 * 4].reshape(-1, 4).max(1); g = np.minimum(1, top / np.maximum(p, 1e-9)); n = 288
    g = uniform_filter1d(minimum_filter1d(g, 2 * n + 1), n); return x * g[:, None]


def layers(song, d):
    """the ad's two versions, before the limiter: {name: (song or ArtFreq FX, ArtFreq)}"""
    g = lambda v: 10 ** (v / 20); y = sf.read(song, dtype='float32')[0][beats(AT):beats(AT) + N]; t = (np.arange(N) / SR / B)[:, None]
    k = np.clip((t - 24) / .012 + .5, 0, 1) * np.clip((34 - t) / .012 + .5, 0, 1) + np.clip((t - 40) / .012 + .5, 0, 1); base = y * (1 - k) + take(d, 'i-cut', 24, 0, 48) * k
    rise = g(TYPE + (TAG - TYPE) * np.clip((t - 11.9) / .1, 0, 1))                                                            # the tag at its full level from the drop on
    end = take(d, 'i-play-tag', 24, 34, 48) * g(TAG)
    tag = take(d, 'i-play-tag', 24, 0, 5) * g(TAG) + take(d, 'i-tag', 24, 5, 16) * rise + take(d, 'i-draw', 24, 16, 24) * g(PICS) + end
    face = take(d, 'i-play-face', 24 + EARLY, 0, 5) * g(FACE) + take(d, 'i-face', 24, 5, 16) * g(FACE) + take(d, 'i-text', 24, 16, 24) * g(PICS) + take(d, 'i-play-face', 24, 34, 40) * g(FACE) + take(d, 'i-play-tag', 24, 40, 48) * g(TAG)
    return {'tag': (base, tag), 'face': (base, face)}


def finished(song, d, out):
    """two bars each, as they sound in the ad: the beat with the tag, with the face, and with the tag cut out"""
    g = lambda v: 10 ** (v / 20); y = sf.read(song, dtype='float32')[0]; n = beats(8); bars = lambda b: y[beats(b):beats(b) + n]; part = lambda name, b: take(d, name, b, 0, 8)[:n]
    for name, x in {'open-tag': bars(24) + part('i-play-tag', 24) * g(TAG), 'open-face': bars(24) + part('i-play-face', 24 + EARLY) * g(FACE), 'end-tag': bars(56) + part('i-play-tag', 56) * g(TAG),
                    'end-face': bars(56) + part('i-play-face', 56) * g(FACE), 'end-cut': part('i-cut', 56)}.items(): sf.write(f'{out}/{name}.wav', shelf(x, 100, -3) * g(-4), SR, subtype='PCM_24')


if __name__ == '__main__':
    import pyloudnorm as pl
    if '--beats' in sys.argv: finished(*sys.argv[1:4]); sys.exit()
    song, d, out = sys.argv[1:4]; db = lambda v: round(10 * np.log10((v ** 2).mean() + 1e-12), 1); s = lambda a, b: slice(beats(a), beats(b))
    for name, (base, art) in layers(song, d).items():
        print(name, 'song / ArtFreq, dB, every 4 beats:', ' '.join(f'{db(base[s(b, b + 4)])}/{db(art[s(b, b + 4)])}' for b in range(0, 48, 4))); x = base + art
        if len(sys.argv) > 4: x = x + keys(sys.argv[4], -31, (KEYS if name == 'tag' else HEY) + CUTS)
        x = shelf(x, 100, -3)
        for _ in range(3): x = limiter(x * 10 ** ((-14 - pl.Meter(SR).integrated_loudness(x)) / 20), 10 ** (-2.5 / 20))
        x[:96] *= np.linspace(0, 1, 96)[:, None]; print('LUFS', round(pl.Meter(SR).integrated_loudness(x), 2), 'peak', round(20 * np.log10(abs(x).max()), 2)); sf.write(f'{out}/mix-{name}.wav', x, SR, subtype='PCM_24')
