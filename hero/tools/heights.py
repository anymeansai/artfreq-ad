"""What ArtFreq played -> how loud each of its lines was, all along the picture.

ArtFreq turns brightness into level in decibels (white = 0 dB, black = -contrast dB), one sine per
line. Each sine's level over time is read back from the recording with a narrow filter at that
line's own frequency, so the ridges in the ad are the recording, not the drawing."""
import os, sys
import numpy as np, soundfile as sf

PLACE = dict(start=0., end=1., low=1000., high=20000., density=160, beats=8, bpm=124., first=4 / 30, contrast=40.)


def line_hz(p=PLACE):
    n = (np.arange(p['density']) + .5) / p['density']
    hz = p['low'] * (p['high'] / p['low']) ** n
    for l in range(1, len(hz)):                     # where lines crowd, ArtFreq nudges each a little (ArtPlan.cpp)
        if n_gap(p, n, l) < 10:
            b = (l * 0x9E3779B9) & 0xFFFFFFFF; b ^= b >> 16; b = (b * 0x85EBCA6B) & 0xFFFFFFFF; b ^= b >> 13
            hz[l] += ((b & 0xFFFF) / 65535 - .5) * 2.5
    return hz


def n_gap(p, n, l):
    r = p['high'] / p['low']; return p['low'] * (r ** n[l] - r ** n[l - 1])


def heights(wav, columns=900, p=PLACE, width=.29):
    """(lines, columns), 0..1, line 0 = the lowest; columns run across the whole length."""
    x, sr = sf.read(wav, dtype='float32'); x = x.mean(1) if x.ndim > 1 else x
    dur = p['beats'] * 60 / p['bpm']; a = int(p['first'] * sr); x = x[a:a + int((dur + .4) * sr)]; n = len(x)
    X = np.fft.rfft(x); fr = sr / n; hz = line_hz(p); gap = np.gradient(hz); out = np.zeros((len(hz), columns), np.float32)
    t = (np.arange(columns) + .5) / columns * dur
    for i, (f, g) in enumerate(zip(hz, gap)):
        s = min(width * g, 14.0); m = max(8, int(np.ceil(4 * s / fr))); c = int(round(f / fr)); k = np.arange(c - m, c + m + 1); ok = (k >= 0) & (k < len(X))
        w = np.exp(-.5 * ((k - f / fr) * fr / s) ** 2); b = np.where(ok, X[np.clip(k, 0, len(X) - 1)], 0) * w
        L = 1 << int(np.ceil(np.log2(max(len(b) * 2, columns)))); z = np.zeros(L, complex); z[:len(b)] = b
        e = np.abs(np.fft.ifft(z)) * L / n * 2
        out[i] = np.interp(t, np.arange(L) / L * n / sr, e)
    return out


def to_unit(e, p=PLACE, top=None):
    top = top or np.percentile(e[e > e.max() * .05], 99.7)
    return np.clip(1 + 20 * np.log10(np.maximum(e, 1e-9) / top) / p['contrast'], 0, 1.02)


if __name__ == '__main__':
    import cv2
    for w in sys.argv[1:]:
        h = to_unit(heights(w)); print(w, h.shape, h.max(), (h > .1).mean()); cv2.imwrite(w.replace('.wav', '-h.png'), cv2.resize((h[::-1] * 255).clip(0, 255).astype(np.uint8), None, fx=1, fy=3, interpolation=0))
