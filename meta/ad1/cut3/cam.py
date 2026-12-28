"""The opening's camera. Pictures count from beat 16 (the drop); a beat is 13.85 pictures."""
SHOTS = [  # from  to   camera              looks at            lens roll      camera              looks at           lens roll f-stop rest
    (0,    27,  (0, 0, 20), (0, 0, 0), 46, 0, (0, 0, 20), (0, 0, 0), 46, 0, 0, 0),                     # flat, no 3D: film.py
    (28,   54,  (-3.5, -4.6, 3.3), (-2.42, -.55, 0), 46, -.09, (-2.6, -4.8, 3.5), (-2.30, -.50, 0), 46, -.05, 1.4, 0),
    (55,  110,  (2.6, -7.0, 8.6), (1.3, -.35, 0), 40, .16, (-.75, -5.2, 19.8), (-1.15, -.20, 0), 46, .40, 0, 1)]


def shot(f): return next(s for s in SHOTS if f <= s[1])


def CAM(f):
    a, b, p0, t0, l0, r0, p1, t1, l1, r1, stop, rest = shot(min(max(0, round(f)), SHOTS[-1][1])); t = min(1.02, max(-.02, (f - a) / (b - a))); k = 1 - (1 - min(1, max(0, t))) ** 4 if rest else t; m = lambda x, y: x + (y - x) * k
    return tuple(map(m, p0, p1)), tuple(map(m, t0, t1)), m(l0, l1), m(r0, r1), stop, t


def keys(): return sorted({f for s in SHOTS[1:] for f in [*range(s[0], s[1], 4), s[1]]})


