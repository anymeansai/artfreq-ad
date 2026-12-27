"""What stands up in the 3D shots of the Meta ads, read back from the recordings.   python3 heights_h.py <song.wav> <takes dir> <out.npz> <noise.wav>
open, drop: the song with ArtFreq's tag added to it, as it is in the ad (beats 0 to 8, beats 12 to 20). holes: ArtFreq FX's output, the tag cut out of the song.
Each is one pass of two bars with the song's own two bars on either side. face: ArtFreq's own lines, one by one."""
import os, sys
import numpy as np, cv2, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/../hero/tools', HERE]
import landscapes as LS, heights as HT, mix_h as M
B, SR = 60 / 135, 48000


def song(x, beat, top=-29., blur=(2., .4), lines=260, cols=2160):
    """x starts at beat 0 of the song's clock; `beat` is where the pass begins"""
    LS.PASS = 24 * B; h = LS.land(x.mean(1), (beat - 8) * B, 150, 19000, cols=cols, lines=lines, slope=3.1, top=top, rng=60., blur=blur); h = np.clip((h - .10) / .80, 0, 1.05); return h ** 1.2 if top > -35 else np.minimum(h, 1)


if __name__ == '__main__':
    path, d, out = sys.argv[1:4]; y = sf.read(path, dtype='float32')[0]; n = len(y); rd = lambda t: sf.read(f'{d}/{t}-ad.wav', dtype='float32')[0]; r = {}
    def lay(x, at, beat): z = np.zeros((n, 2), np.float32); i = M.beats(at) - M.START; q = x[i:i + M.beats(8)]; k = M.beats(beat); z[k:k + len(q)] = q * 10 ** (M.TAG / 20); return z          # one pass of the tag
    for name, beat in (('open', 24), ('drop', 36)): t = lay(rd('h-tag'), 24, beat); r[name] = song(y + t, beat); r[name + '_words'] = song(t, beat)
    # ArtFreq FX: the song as it goes in, and of that the part it takes out, measured with steady noise through the very same take (drums smear the lower row for an analyser)
    q, _ = sf.read(sys.argv[4], dtype='float32'); c = rd('h-cut-noise'); z = np.zeros((n + SR, 2), np.float32); z[M.START:M.START + len(c)] = c; LS.PASS = 24 * B; look = lambda x, top, rng, blur: LS.land(x.mean(1), 48 * B, 150, 19000, cols=2160, lines=260, slope=3.1, top=top, rng=rng, blur=blur)
    cut = np.clip(((look(q, -20., 100., (3., .6)) - look(z, -20., 100., (3., .6))) * 100 - 5) / 12, 0, 1); m = np.clip((look(y, -42., 60., (2., .4)) - .1) / .8, 0, 1).astype(np.float32)
    m = cv2.GaussianBlur(cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 7))), (0, 0), sigmaX=3, sigmaY=.7); cut[:, :712] = 0; cut[:, 1448:] = 0; r['holes'] = m * (1 - cut); r['holes_words'] = cut          # one tag: half letters of the passes before and after would read as a typo
    p = dict(start=0., end=1., low=1000., high=20000., density=210, beats=32, bpm=135., first=0., contrast=45.); e = HT.heights(f'{d}/h-eyes-ad.wav', 3600, p); hz = HT.line_hz(p)
    k = cv2.GaussianBlur((e ** 2).astype(np.float32), (0, 0), sigmaX=16, sigmaY=.01) ** .5; low = np.clip((2300 - hz) / 250, 0, 1)[:, None]; e = e * (1 - low) + k * low          # down there neighbouring lines beat with each other
    f = HT.to_unit(e, p)[(hz > 1070) & (hz < 19100)][:, int(.355 * 3600):int(.645 * 3600)]
    m = f.mean(1); n = np.array([np.median(np.r_[m[max(0, i - 3):i], m[i + 1:i + 4]]) for i in range(len(m))]); bad = [i for i in range(3, len(m) - 3) if m[i] < .86 * n[i]]; print('lines read between two others', bad)
    for i in bad: ok = [j for j in range(max(0, i - 4), min(len(m), i + 5)) if j not in bad]; f[i] = f[ok].mean(0)
    r['face'] = cv2.GaussianBlur(f.astype(np.float32), (0, 0), sigmaX=1.2, sigmaY=.35)
    for n, h in r.items(): print(n, h.shape, np.percentile(h, [5, 50, 95, 100]).round(3)); cv2.imwrite(out.replace('.npz', f'-{n}.png'), (np.clip(h[::-1], 0, 1) * 255).astype(np.uint8))
    np.savez_compressed(out, **{n: h.astype(np.float16) for n, h in r.items()})
