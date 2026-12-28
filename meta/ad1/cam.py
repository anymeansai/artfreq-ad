"""The camera: one slow glide a shot, along the window, never round it; every cut is on a beat (130 BPM, 13.85 pictures a beat).
A shot: first and last picture, where the camera is and what it looks at, at its start and at its end, lens, roll, how open the lens is, and whether it comes to rest."""
SHOTS = [  # from  to    camera             looks at             lens roll      camera             looks at           lens roll  f-stop rest
    (0,    55,  (3.7, -5.4, 3.5),  (2.45, .02, 0),  30, .20,  (2.5, -5.9, 3.7),  (1.55, -.15, 0), 30, .14, 1.1, 0),     # the word is typed: low over the keys, the text box and the letters behind them
    (56,  110,  (-5.6, -6.2, 1.7), (-3.1, -1.9, 0), 40, 0,    (-2.7, -6.4, 1.9), (-.9, -1.7, 0), 40, 0,   .7, 0),      # along the knobs, the word playing behind them
    (111, 221,  (2.6, -12.4, 21.0), (.35, -1.15, 0), 46, .03,  (0, -8.6, 24.6),   (0, -.95, 0),    46, 0,   0, 1),       # the whole window
    (222, 276,  (-3.9, -7.4, 4.2), (-1.25, -.35, 0), 34, -.10, (-2.7, -7.5, 4.7), (-.95, -.35, 0), 34, -.07, 1.4, 0),   # a smiley gets drawn
    (277, 318,  (2.6, -6.0, 3.2),  (-.1, -.45, 0),  34, .08,  (1.4, -6.2, 3.5),  (-.3, -.45, 0),  34, .05, 1.0, 0),      # and plays
    (319, 359,  (-1.2, -10.0, 16.4), (-1.35, -.35, 0), 46, 0,  (-1.3, -9.2, 15.0), (-1.32, -.40, 0), 46, 0, 0, 0),      # the mark is dropped in
    (360, 442,  (3.0, -7.6, 4.6),  (-.55, .15, 0),  34, .10,  (1.4, -7.9, 5.1),  (-.85, .10, 0),  34, .06, 1.4, 0)]     # and plays


def shot(f): return next(s for s in SHOTS if f <= s[1])


def CAM(f):
    """camera, what it looks at, lens, roll, f-stop (0: all sharp), how far the shot is, 0 to 1"""
    a, b, p0, t0, l0, r0, p1, t1, l1, r1, stop, rest = shot(min(max(0, round(f)), SHOTS[-1][1])); t = min(1.02, max(-.02, (f - a) / (b - a))); k = 1 - (1 - min(1, max(0, t))) ** 3 if rest else t; m = lambda x, y: x + (y - x) * k
    return tuple(map(m, p0, p1)), tuple(map(m, t0, t1)), m(l0, l1), m(r0, r1), stop, t


def keys(): return sorted({f for s in SHOTS for f in [*range(s[0], s[1], 3 if s[0] == 56 else 6), s[1]]})      # the pictures whose metal gets rendered; film.py makes the ones between from their neighbours
