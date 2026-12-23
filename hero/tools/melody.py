"""The line Ad F paints: a melody. It rests on notes of the song's key (G sharp minor) and glides between
them, so that what is drawn can be sung.   python3 melody.py <out.txt>   -> "x y" rows, 0..1 of the canvas"""
import sys
import numpy as np

LO, HI, BEATS = 200., 8000., 8
NOTES = [(0.00, 'G#4'), (1.10, 'B4'), (2.10, 'D#5'), (3.10, 'G#5'), (4.10, 'B5'), (5.05, 'D#6'), (6.10, 'G#6'), (7.20, 'D#6'), (8.2, 'D#6')]     # from which beat
SEMI = {'C': 0, 'C#': 1, 'D': 2, 'D#': 3, 'E': 4, 'F': 5, 'F#': 6, 'G': 7, 'G#': 8, 'A': 9, 'A#': 10, 'B': 11}
def hz(n): return 440 * 2 ** ((SEMI[n[:-1]] + 12 * (int(n[-1]) + 1) - 69) / 12)
def height(f): return np.log(f / LO) / np.log(HI / LO)


def line(x):
    """How high the line is (0..1 of the canvas) at x (0..1 of the length)."""
    b = np.asarray(x, float) * BEATS; y = np.full(b.shape, height(hz(NOTES[0][1])))
    for (_, a), (t, n) in zip(NOTES, NOTES[1:]):
        q = np.clip((b - t + .52) / .52, 0, 1); y += (height(hz(n)) - height(hz(a))) * q ** 3 * (q * (6 * q - 15) + 10)
    return y


if __name__ == '__main__':
    x = np.linspace(-.01, 1.01, 700); open(sys.argv[1], 'w').write('\n'.join(f'{a:.5f} {b:.5f}' for a, b in zip(x, line(x)))); print([(n, round(float(height(hz(n))), 3)) for _, n in NOTES])
