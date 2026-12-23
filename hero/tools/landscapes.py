"""Ad F: how loud every line of the canvas is at every moment of a pass, read back from the recordings.
    python3 landscapes.py <folder of recordings> <out.npz> <the picture ArtFreq got>
hook, song, drop, carve, draw, draw2: ArtFreq FX's output (drop: the face in Carve + Draw on beat 32, from the filmed take). face, line: ArtFreq's own."""
import sys
import numpy as np, cv2, soundfile as sf

PASS = 8 * 60 / 124


def land(x, t0, lo, hi, cols=960, lines=160, n=4096, slope=4.5, top=-27.5, rng=60., blur=(3., .6)):
    """(lines, cols), 0..1, line 0 = the lowest. slope: tilted as analysers show music (dB per octave)."""
    c = (np.arange(cols) + .5) / cols * PASS + t0; x = np.pad(x, (n, 2 * n)); w = np.blackman(n); r = hi / lo; f = lo * r ** ((np.arange(lines) + .5) / lines); st = r ** (.5 / lines)
    out = np.zeros((lines, cols), np.float32); at = np.maximum((c * 48000).astype(int) + n // 2, 0); a, b = (f / st * n * 4 / 48000).astype(int), (f * st * n * 4 / 48000).astype(int)
    for k in range(0, cols, 120):
        F = np.abs(np.fft.rfft(np.stack([x[i:i + n] * w for i in at[k:k + 120]]), n * 4)) / w.sum() * 2
        for j in range(lines): out[j, k:k + 120] = np.sqrt((F[:, a[j]:max(b[j], a[j]) + 1] ** 2).mean(1))
    if n < 8192:                                                      # the lows need a longer look to keep neighbouring lines apart
        low = land(x[n:-2 * n], t0, lo, hi, cols, lines, 8192, slope, top, rng, None); k = np.clip((np.log(f) - np.log(500)) / np.log(3), 0, 1)[:, None]
    db = 20 * np.log10(out + 1e-9) + slope * np.log2(f / 1000)[:, None]; h = np.clip((db - (top - rng)) / rng, 0, 1.05).astype(np.float32)
    if n >= 8192: return h
    return cv2.GaussianBlur((h * k + low * (1 - k)).astype(np.float32), (0, 0), sigmaX=blur[0], sigmaY=blur[1])


def load(p): return sf.read(p, dtype='float32')[0].mean(1)


if __name__ == '__main__':
    d, out = sys.argv[1:3]; song, hook = load(f'{d}/f-carve-song.wav'), load(f'{d}/f-hook-song.wav'); B = 60 / 124
    r = {'hook': land(hook, 0, 100, 20000)} | {n: land(song, b * B, 100, 20000) for n, b in (('song', 24), ('carve', 32), ('draw', 40), ('draw2', 48))} | {'drop': land(load(f'{d}/f-type-song.wav'), 32 * B, 100, 20000)}
    # ArtFreq alone: levelled by one smooth curve over frequency, the one that puts its loud parts where the picture has them
    h = land(load(f'{d}/f-face.wav'), 2 / 30, 200, 8000, slope=0., top=0., rng=90., blur=(2.5, .5)); v = cv2.resize(cv2.imread(sys.argv[3], 0).astype(np.float32) / 255, h.shape[::-1], interpolation=cv2.INTER_AREA)[::-1]
    db = 90 * h - 90; want = 50 * v - 50; off = np.array([np.median((want - db)[j][v[j] > .35]) if (v[j] > .35).sum() > 20 else np.nan for j in range(len(h))]); ok = ~np.isnan(off); off = np.interp(np.arange(len(h)), np.where(ok)[0], off[ok]); off = cv2.GaussianBlur(off.astype(np.float32)[None], (0, 0), 5, borderType=cv2.BORDER_REPLICATE)[0]
    r['face'] = np.clip(1 + (db + off[:, None]) / 50, 0, 1.02)
    x = load(f'{d}/f-line.wav')[int(2 / 30 * 48000):]; k = 400; e = np.sqrt((x[:len(x) // k * k].reshape(-1, k) ** 2).mean(1)); r['line'] = np.interp(np.linspace(0, PASS, 960), np.arange(len(e)) * k / 48000, cv2.GaussianBlur(e.astype(np.float32)[None], (0, 0), 2)[0])
    for n, h in r.items(): print(n, h.shape, np.percentile(h, [5, 50, 95, 100]).round(3))
    np.savez_compressed(out, **{n: h.astype(np.float16) for n, h in r.items()})
