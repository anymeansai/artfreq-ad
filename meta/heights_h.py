"""What stands up in the 3D shots of Ad H, read back from the recordings.   python3 heights_h.py <takes dir> <out.npz>
copy, maya: ArtFreq FX's output, three passes of its two bars, the one with the message in the middle. face: ArtFreq's own lines, one by one."""
import os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../hero/tools')
import landscapes as LS, heights as HT
B = 60 / 135; START = 160 / 30                                         # the FX take's sound starts at picture 160 of the song's clock


def song(x, beat, lines=260, cols=2160):
    LS.PASS = 24 * B; h = LS.land(x, (beat - 8) * B - START, 150, 19000, cols=cols, lines=lines, slope=3.1, top=-29., rng=60., blur=(2., .4)); return np.clip((h - .10) / .80, 0, 1.05) ** 1.2


if __name__ == '__main__':
    d, out = sys.argv[1:3]; x = LS.load(f'{d}/h-fx-ad.wav'); r = {'copy': song(x, 24), 'maya': song(x, 40)}
    p = dict(start=0., end=1., low=1000., high=20000., density=210, beats=32, bpm=135., first=0., contrast=45.); e = HT.heights(f'{d}/h-eyes-ad.wav', 3600, p); hz = HT.line_hz(p)
    k = cv2.GaussianBlur((e ** 2).astype(np.float32), (0, 0), sigmaX=16, sigmaY=.01) ** .5; low = np.clip((2300 - hz) / 250, 0, 1)[:, None]; e = e * (1 - low) + k * low          # down there neighbouring lines beat with each other
    f = HT.to_unit(e, p)[(hz > 1070) & (hz < 19100)][:, int(.355 * 3600):int(.645 * 3600)]
    r |= {n + '_words': song(LS.load(f'{d}/h-only-ad.wav'), b) for n, b in (('copy', 24), ('maya', 40))}               # the same take over silence: which part of it ArtFreq FX drew
    m = f.mean(1); n = np.array([np.median(np.r_[m[max(0, i - 3):i], m[i + 1:i + 4]]) for i in range(len(m))]); bad = [i for i in range(3, len(m) - 3) if m[i] < .86 * n[i]]; print('lines read between two others', bad)
    for i in bad: ok = [j for j in range(max(0, i - 4), min(len(m), i + 5)) if j not in bad]; f[i] = f[ok].mean(0)
    r['face'] = cv2.GaussianBlur(f.astype(np.float32), (0, 0), sigmaX=1.2, sigmaY=.35)
    for n, h in r.items(): print(n, h.shape, np.percentile(h, [5, 50, 95, 100]).round(3)); cv2.imwrite(out.replace('.npz', f'-{n}.png'), (np.clip(h[::-1], 0, 1) * 255).astype(np.uint8))
    np.savez_compressed(out, **{n: h.astype(np.float16) for n, h in r.items()})
