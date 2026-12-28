"""The cameras of the 3D shots. A shot is the window it looks at, its pictures, and where the camera is: (picture of the shot, position, looks at, lens, roll, f-stop), ...
One slow move that comes to rest. The sheet is flat in x and y; z is towards the camera. ArtFreq is 11.2 x 7.2, ArtFreq FX 9.72 x 5.94."""
import math
SIZE = {'af': (11.2, 7.2), 'fx-a': (9.72, 5.94), 'fx-b': (9.72, 5.94)}
SHOTS = {  # name: window, pictures, first picture in the ad, camera: from, to, and how many pictures the move takes
    'open':  dict(win='fx-b', n=67, at=0,   a=((-1.6, -7.2, 15.2), (-.05, -.15, 0), 46, -.10, 0), b=((1.5, -8.2, 17.6), (0, -.05, 0), 46, .05, 0), move=66, ease='line'),
    'drop':  dict(win='af',   n=53, at=160, a=((-2.55, -1.75, 1.75), (-1.92, .50, 0), 46, -.20, 2.0), b=((-2.2, -5.0, 9.5), (-1.28, -.22, 0), 46, .05, 0), move=44, ease='out'),
    'dropt': dict(win='af',   n=53, at=160, a=((-2.55, -1.75, 1.75), (-1.92, .50, 0), 46, -.20, 2.0), b=((-2.9, -8.63, 16.7), (-1.30, -.15, 0), 46, .05, 0), move=44, ease='out'),          # the same with the tag, which is wider than the face
    'holes': dict(win='fx-a', n=53, at=427, a=((2.6, -2.9, 2.4), (1.55, .25, 0), 46, .16, 2.2), b=((1.8, -8.2, 17.4), (0, -.10, 0), 46, -.17, 0), move=44, ease='out'),
    'logo':  dict(win='af',   n=54, at=533, a=((-3.1, -1.6, 1.9), (-1.75, .75, 0), 46, .22, 2.0), b=((-2.0, -4.6, 14.4), (-1.22, .06, 0), 46, .03, 0), move=46, ease='out'),
    # both plug-ins side by side, two plates of one picture: from the name in ArtFreq FX back to where the end card has the two windows
    'endl':  dict(win='af',   n=54, at=587, move=50, ease='land', put=(-5.792, 1.158, 1.)),
    'endr':  dict(win='fx-a', n=54, at=587, move=50, ease='land', put=(5.792, 1.336, 11.2 / 9.72))}
TIGER = {  # the third ad (meta/t): its first picture of every shot is in meta/t/edit.py. 'step': a plate every so many pictures; 'up': the window stays upright, as a sketch with the same numbers shows it
    'x-open':  dict(win='fx-b', n=117, at=0,    a=((5.21, -7.08, 11.9), (.16, .35, 0), 46, .10, 0), b=((-2.4, -8.3, 22.4), (0, -.74, 0), 46, -.03, 0), move=112, ease='land', step=6, up=True),
    'x-dens':  dict(win='af',   n=116, at=465,  a=((-5.5, -8.9, 5.3), (-3.35, -1.0, 0), 36, 0, 0), still=True),
    'x-level': dict(win='af',   n=88,  at=842,  a=((-3.4, -8.9, 4.6), (-1.42, -1.35, 0), 25, 0, 0), still=True),
    'x-cut':   dict(win='fx-a', n=116, at=930,  a=((-3.9, -3.6, 1.9), (-1.9, -.2, 0), 46, -.22, 2.2), b=((-3.0, -8.0, 21.5), (0, -.74, 0), 46, .04, 0), move=70, ease='out', up=True),
    'x-depth': dict(win='fx-a', n=116, at=1452, a=((4.3, 4.9, 9.2), (.32, 1.0, 0), 26.5, 0, 0), still=True),
    'x-logo':  dict(win='af',   n=88,  at=1568, a=((1.3, 2.6, 2.3), (-1.3, .3, 0), 46, .16, 2.0), b=((.8, -4.6, 15.4), (-1.22, -.3, 0), 46, -.03, 0), move=76, ease='out', up=True)}
STILL = {  # the dials: the camera stands still while something is turned
    'dens':  dict(win='af',   n=53, at=320, a=((-3.75, -8.4, 5.6), (-3.6, -1.7, 0), 38, 0, 0)),
    'depth': dict(win='fx-a', n=53, at=427, a=((2.1, 6.2, 6.6), (1.65, .2, 0), 30, 0, 0))}
SHOTS.update({k: {**v, 'b': v['a'], 'move': 1, 'ease': 'line', 'still': True} for k, v in {**STILL, **{k: v for k, v in TIGER.items() if 'still' in v}}.items()})
SHOTS.update({k: v for k, v in TIGER.items() if 'still' not in v})
LAND = dict(a=((2.32, -8.33, 21.2), (6.05, 1.55, 0), 46, -.15, 0), b=((0, 0, 58.96), (0, 0, 0), 46, 0, 0))          # at 58.96 a window 11.2 wide is 466 pixels of the frame: edit.py's end card


def cam(name, i):
    """picture i of the shot: position, target, lens, roll, f-stop"""
    s = {**LAND, **SHOTS[name]} if 'put' in SHOTS[name] else SHOTS[name]; t = i / s['move']
    if s['ease'] == 'land': t = min(1, t); k = t * t * t * (t * (6 * t - 15) + 10)
    else: k = t if s['ease'] == 'line' else 1 - (1 - min(1, max(0, t))) ** 3; k = k + .012 * max(0, t - 1) if s['ease'] == 'out' else k          # it never quite stops
    m = lambda x, y: x + (y - x) * k; p0, q0, l0, r0, f0 = s['a']; p1, q1, l1, r1, f1 = s['b']; d = lambda p, q: math.dist(p, q)
    q = tuple(map(m, q0, q1)); v0 = [a - b for a, b in zip(p0, q0)]; v1 = [a - b for a, b in zip(p1, q1)]; r = d(p0, q0) * (d(p1, q1) / d(p0, q0)) ** k; v = [m(a / d(p0, q0), b / d(p1, q1)) for a, b in zip(v0, v1)]; n = math.hypot(*v)          # turns and moves away evenly, whatever the distance
    p = tuple(a + r * b / n for a, b in zip(q, v))
    if 'put' in s: X, Y, z = s['put']; p, q = (((v[0] - X) / z, (v[1] - Y) / z, v[2] / z) for v in (p, q))          # the same camera, seen from a window that stands at X, Y and is z times its own size
    return p, q, m(l0, l1), m(r0, r1), f0 or f1


def keys(name):
    """the pictures whose metal is rendered; between them it is moved along (film3d.py)"""
    s = SHOTS[name]; n = s['n']
    if 'still' in s: return [0]
    if 'step' in s: return sorted({*range(0, n, s['step']), n - 1})
    return sorted({*range(0, n, 6), n - 1}) if s['ease'] != 'out' else sorted({0, 1, 2, 3, 4, 6, 8, 10, 12, 15, 18, 22, 26, 30, 35, 40, 46, *range(54, n - 1, 10), n - 1})
