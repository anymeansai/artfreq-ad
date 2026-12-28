"""The opening of the third cut: words that ArtFreq plays, as large as the phone; then the instrument itself on an orange table.
    python3 opening.py <takes> <plates> <out.mp4 | out dir> [--frames 0-110] [--stills a,b]"""
import argparse, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cam                                                         # this cut's, before the first cut's film.py looks for one
sys.path.insert(0, HERE + '/..')
import cv2, numpy as np, film as one
from film import Cuts, W, H
one.ZERO = 222; one.END = 9999; FRAMES = 111
FLAT = 28; FROM, TO = (146.5, 366, 5.35), (146.5, 366, 5.65)           # which point of the window is in the middle, how many times larger


class Opening(one.Film):
    def shot(s, f): return 'c-open', 'open'

    def big(s, f):
        t = s.take('c-open'); im, _ = t.picture(f); k = (1 - (1 - f / FLAT) ** 2); cx, cy, z = (a + (b - a) * k for a, b in zip(FROM, TO)); z *= 1 + .035 * np.exp(-((f % 13.85) / 3.2)); S = t.scale; q = z / S          # and a small kick on the beat
        return cv2.warpAffine(im, np.float32([[q, 0, 540 - cx * z], [0, q, 800 - cy * z]]), (W, H), flags=cv2.INTER_CUBIC, borderValue=(6, 7, 10))

    def frame(s, f): return s.big(f) if f < FLAT else one.Film.frame(s, f)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(k) for k in ('takes', 'plates', 'out')]; p.add_argument('--frames', default=f'0-{FRAMES - 1}'); p.add_argument('--stills'); a = p.parse_args(); s = Opening(a.takes, a.plates, words=False); cv2.setNumThreads(2)
    if a.stills: os.makedirs(a.out, exist_ok=True); [cv2.imwrite(f'{a.out}/{f:04d}.png', s.frame(f)[..., ::-1]) for f in map(int, a.stills.split(','))]; sys.exit()
    b, z = map(int, a.frames.split('-')); ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '8', '-pix_fmt', 'yuv420p', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_trc', 'bt709', '-color_primaries', 'bt709', a.out], stdin=subprocess.PIPE)
    for f in range(b, z + 1): ff.stdin.write(s.frame(f).tobytes())
    ff.stdin.close(); sys.exit(ff.wait())
