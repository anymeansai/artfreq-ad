"""The finished sound of the ad, printed: three pieces of a plain spectrogram, loud is light, on white paper.
    python3 page.py <mix.wav> <out.png>      (strips(): the same for the edit, how far each strip is printed)"""
import sys
import numpy as np, cv2, soundfile as sf
B = 60 / 135
# first beat, beats, left, top, width, height, lowest and highest frequency: KYLE and MAYA side by side, the two faces under them
ROWS = [(0., 4.55, 66, 510, 468, 340, 130, 17000), (16., 4.55, 546, 510, 468, 340, 130, 17000), (24., 8., 66, 862, 948, 386, 800, 20000)]


def strip(x, t0, dur, w, h, lo=130, hi=17000, sr=48000, n=4096, slope=4.0, top=-29., rng=50., gamma=1.3):
    x = np.pad(x, (n, 2 * n)); win = np.hanning(n); f = lo * (hi / lo) ** ((np.arange(h) + .5) / h); m = np.zeros((h, w), np.float32); r2 = (hi / lo) ** (.5 / h)
    a, b = np.floor(f / r2 * n * 4 / sr).astype(int), np.ceil(f * r2 * n * 4 / sr).astype(int)
    for c in range(w):
        i = int((t0 + (c + .5) / w * dur) * sr) + n - n // 2; F = np.abs(np.fft.rfft(x[i:i + n] * win, n * 4)) / win.sum() * 2; m[:, c] = [F[p:q + 1].max() for p, q in zip(a, b)]
    d = 20 * np.log10(m + 1e-9) + slope * np.log2(f / 1000)[:, None]; return (np.clip((d - top + rng) / rng, 0, 1) ** gamma)[::-1]


def strips(wav):
    x = sf.read(wav, dtype='float32')[0].mean(1); return [(l, y, strip(x, b * B, k * B, w, h, lo, hi)) for b, k, l, y, w, h, lo, hi in ROWS]


if __name__ == '__main__':
    im = np.full((1920, 1080), 246, np.uint8)
    for l, y, v in strips(sys.argv[1]): im[y:y + v.shape[0], l:l + v.shape[1]] = (9 + 246 * v).astype(np.uint8)
    cv2.imwrite(sys.argv[2], im)
