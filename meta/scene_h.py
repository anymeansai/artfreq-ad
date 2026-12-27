"""The 3D shots of the two Meta ads: recordings standing up, no window around them.
    python3 scene_h.py <land.npz> <out dir> <open|drop|holes|face> --frames 0,30 [--scale .4 --spp 6 --threads 4 --no-blur]
    open: the tag, first picture of the ad to the window (0-67). drop: the same on the drop (160-213). holes: cut out by ArtFreq FX (427-480).
    These are the ad's own numbers; the face counts from its own first picture (0-67), because each ad has it somewhere else. A frame that exists is skipped."""
import sys, os, math, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/../hero/scene', HERE + '/../hero/tools']
import numpy as np, bpy, cv2
import rig
from geo import link
from ridges import Ridges
from shots import Track
BEAT = 40 / 3


def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Land(Ridges):
    """lines x cols over a plain of width w and depth d, its middle at x = 0, its front edge at y = 0"""
    def __init__(s, lines, cols, w, d, radius):
        super().__init__(lines, cols, link(bpy.data.objects.new('ground', None)), None, z=0., radius=radius)
        s.x = ((np.arange(cols) + .5) / cols - .5).astype(np.float32) * w; s.y = ((np.arange(lines) + .5) / lines * d).astype(np.float32)
        q = next(n for n in s.skin_mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs; q['Roughness'].default_value = .6; q['Specular IOR Level'].default_value = .2


class Song:
    """Two bars of the song, W wide, with the same song on either side of them."""
    W, D, amp = 4.6, 6.7, 1.35
    # where the flat plain has to lie to be the canvas of ArtFreq's window in the next shot (edit_h.Film.af): pixels a unit, its depth, the camera's place over it
    PX = 764.7 * 948 / 824 / 4.6; FLAT = 463 * 948 / 824 / PX * math.log(19000 / 150) / math.log(200)
    TOP = (-(66 + 47.9 * 948 / 824 + 764.7 * 948 / 824 / 2 - 540) / PX, None)

    def __init__(s, h, words, first):
        s.h, s.first = h, first; s.land = Land(h.shape[0], h.shape[1], 3 * s.W, s.D, .0105); s.u = (np.arange(h.shape[1]) + .5) / h.shape[1] * 24 - 8          # beats after the pass began
        w = cv2.GaussianBlur(np.clip((words - .25) / .3, 0, 1), (0, 0), sigmaX=2, sigmaY=.6); s.words = w * 1.15; s.w = w; s.col = np.maximum(h, .84 * w * np.clip(words / .55, 0, 1))                     # ArtFreq draws both rows equally loud
        s.near = .16 + .84 * ss(-1.0, -.1, s.u) * ss(9.0, 8.1, s.u)                             # what lies before and after these two bars is in the dark

    def lit(s, f, song=.42):
        """the tag is lit, the song around it less; what sounds right now shines, and glows on for a moment"""
        t = (f - s.first) / BEAT - s.u; return (song * (1 - s.w) + s.words) * s.near * (1 + 1.7 * np.exp(-np.maximum(t, 0) / .6) * ss(-.10, .02, t))

    def tone(s): return np.clip((s.col - .10) / .80, 0, 1)

    def lie(s, up):
        """up: how high every point stands, 0 to 1"""
        z = s.h * s.amp * up; P = np.empty(s.h.shape + (3,), np.float32); at = s.land.cu.attributes['position'].data; at.foreach_get('vector', P.reshape(-1)); P[..., 2] = z + s.land.r; at.foreach_set('vector', P.ravel()); s.land.cu.update_tag()
        me = s.land.skin.data; q = np.empty((len(me.vertices), 3), np.float32); me.vertices.foreach_get('co', q.reshape(-1)); q = q.reshape(s.land.n, -1, 3); k = np.broadcast_to(up, s.h.shape)[:, ::2][:, :q.shape[1]]; q[..., 2] = np.where(q[..., 2] > 0, q[..., 2] * k, q[..., 2]) - .004; me.vertices.foreach_set('co', q.ravel()); me.update()

    @staticmethod
    def jump(u, settle=.72):
        """up on the beat, over the top, and down to where it stays; u in twelfths of a second or so"""
        u = np.maximum(u, 0); up = 1 - np.exp(-5.2 * u) * np.cos(6.0 * u); return up * (settle + (1 - settle) * np.exp(-np.maximum(u - .35, 0) * 3.2))


class Tag(Song):
    def __init__(s, *a):
        super().__init__(*a); w = cv2.GaussianBlur(s.w, (0, 0), sigmaX=6, sigmaY=1.5); s.h = s.h * (.5 + .5 * np.clip(w * 1.4, 0, 1))          # the song stands half as high as the tag: a kick in front of it hides letters


class Open(Tag):
    """The tag is up on the first picture already, whole and readable. One move: up over it, until it lies under the lens as flat as ArtFreq draws it;
    on the way the song goes away, because ArtFreq's window shows only ArtFreq."""
    Y0 = (Song.D - Song.FLAT) * .42; OVER = (Song.TOP[0], Y0 + 104.2 / Song.PX, 0); FAR = 1920 / Song.PX * 40 / 36
    CAM = Track((0, (0, 2.45, .30), 0, 46, 9.9, 34, 12), (30, (0, 2.45, .30), 0, 48, 9.5, 34, 12), (60, OVER, 0, 90, FAR, 40, 16), (80, OVER, 0, 90, FAR, 40, 16))

    def pose(s, f):
        k = float(ss(30, 58, f)); away = float(ss(30, 50, f)); delay = 3.5 * np.clip(s.u / 8, 0, 1); up = s.jump((f + 6 - delay) / 12)[None] * np.ones_like(s.h)
        s.land.set(s.h, amp=s.amp, power=1.15 + .15 * k, taper=.02, light=(-.55, .30, .78), shade=.75 * (1 - k) + .15 * k, glow=s.lit(f, .42 * (1 - away)) * (1 + 1.0 * math.exp(-f / 4)), color_of=s.tone())
        s.lie(up * (1 - .985 * k) * (s.w + (1 - s.w) * (1 - .97 * away))); e = s.land.ob.parent; e.scale = (1, 1 + (s.FLAT / s.D - 1) * k, 1); e.location.y = (s.D - s.FLAT) * .42 * k


class Drop(Tag):
    CAM = Track((160, (0, 2.10, .30), 0, 48, 9.6, 34, 12), (214, (0, 2.15, .30), 0, 51, 9.0, 34, 12))

    def pose(s, f):
        up = s.jump((f - 160 + 3 - 3.5 * np.clip(s.u / 8, 0, 1)) / 12)
        s.land.set(s.h, amp=s.amp, power=1.15, taper=.02, light=(-.55, .30, .78), glow=s.lit(f, .42) * (1 + 1.3 * math.exp(-max(0, f - 160) / 4)), color_of=s.tone()); s.lie(up)


class Holes(Song):
    """What ArtFreq FX leaves of the song: the letters are where nothing sounds any more. From down in one of them, back and up over the whole tag."""
    amp = .60
    CAM = Track((427, (-.62, 3.70, .10), 12, 44, 3.0, 30, 9), (432, (-.60, 3.68, .10), 11, 45, 3.1, 30, 9), (453, (0, 1.95, .10), 0, 66, 10.3, 34, 20), (481, (0, 1.92, .10), 0, 70, 9.9, 34, 20))

    def pose(s, f):
        t = (f - s.first) / BEAT - s.u; glow = .78 * (1 - s.w) * s.near * (1 + .9 * np.exp(-np.maximum(t, 0) / .6) * ss(-.10, .02, t))
        s.land.set(s.h, amp=s.amp, power=1.0, taper=.02, light=(-.55, .30, .78), shade=.85, glow=glow, color_of=np.clip((s.h - .10) / .80, 0, 1) * .86)


class Face:
    """ArtFreq's own lines: nothing around them, because nothing else sounds in ArtFreq. How bright a line is, is the recording as it is;
    how high it stands is the recording without what is smaller than an eye, or the eyes would stand up like crowns."""
    W, D = 5.6, 9.2
    CAM = Track((0, (-1.20, 4.72, .75), 0, 76, 2.5, 30, 5), (7, (-1.195, 4.72, .75), 0, 76, 2.54, 30, 5), (36, (0, 4.05, .55), 0, 84, 9.9, 45, 12), (68, (0, 4.02, .55), 0, 85, 9.4, 45, 12))

    def __init__(s, h):
        s.h = h; s.land = Land(h.shape[0], h.shape[1], s.W, s.D, .0145); s.u = (np.arange(h.shape[1]) + .5) / h.shape[1]; k = lambda a, b: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (a, b))
        g = cv2.morphologyEx(cv2.morphologyEx(h, cv2.MORPH_OPEN, k(121, 23)), cv2.MORPH_CLOSE, k(61, 9)); v = np.linspace(0, 1, len(h))[:, None]; eyes = ss(.44, .47, v) * ss(.58, .55, v); x = np.abs(s.u - .5)[None]; eyes = eyes * ss(.10, .13, x) * ss(.44, .40, x)
        c = np.clip((h - .06) / .94, 0, 1); s.tone = np.where(c > .64, .64 + .6 * (c - .64), c)
        s.g = cv2.GaussianBlur((g * eyes + h * (1 - eyes)).astype(np.float32), (0, 0), sigmaX=6, sigmaY=1.1) * ss(0, .12, cv2.GaussianBlur(h, (0, 0), 3))

    def pose(s, f):
        g = .85
        for first in (1.24,): t = f / BEAT - (first + 2.68 * s.u); g = g + 1.0 * np.exp(-np.maximum(t, 0) / .5) * ss(-.12, .02, t)          # what sounds shines: the face begins 1.24 beats into its two bars
        s.land.set(s.g, amp=2.2, power=1.35, thick=np.clip(s.h / .05, 0, 1), light=(-.50, .42, .76), glow=g * ss(1, .95, (np.arange(len(s.h))[:, None] + .5) / len(s.h)), color_of=s.tone)


def build(land, shot):
    d = np.load(land); g = lambda k: d[k].astype(np.float32)
    return Face(g('face')) if shot == 'face' else {'open': Open, 'drop': Drop, 'holes': Holes}[shot](g(shot), g(shot + '_words'), {'open': 0, 'drop': 160, 'holes': 426.667}[shot])


if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(k) for k in ('land', 'out', 'shot')]; p.add_argument('--frames'); p.add_argument('--scale', type=float, default=1.); p.add_argument('--spp', type=int, default=9); p.add_argument('--threads', type=int, default=4); p.add_argument('--no-blur', action='store_true'); p.add_argument('--save', help='keep the scene as it stands in the first of the frames: a .blend'); a = p.parse_args()
    sc = rig.reset(); rig.render_setup(sc, a.scale, a.spp, blur=not a.no_blur); sc.cycles.adaptive_min_samples = min(9, a.spp); sc.cycles_curves.shape = 'THICK_LINEAR'; sc.render.threads_mode = 'FIXED'; sc.render.threads = a.threads
    bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.055, .055, .062, 1); bg.inputs[1].default_value = 0
    c = bpy.data.cameras.new('cam'); o = link(bpy.data.objects.new('cam', c)); sc.camera = o; o.rotation_mode = 'QUATERNION'; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; c.clip_start = .01; c.dof.use_dof = True
    s = build(a.land, a.shot); fr = []
    for part in a.frames.split(','):
        if '-' in part: r, _, st = part.partition(':'); x, y = map(int, r.split('-')); fr += list(range(x, y + 1, int(st or 1)))
        else: fr.append(int(part))
    os.makedirs(a.out, exist_ok=True)
    for f in fr:
        out = f'{a.out}/{f:04d}.exr'
        if os.path.exists(out): continue
        t0 = time.time(); o.animation_data_clear(); c.animation_data_clear(); c.dof.animation_data_clear() if hasattr(c.dof, 'animation_data_clear') else None
        for k in (f - 1, f, f + 1):
            q, pos, lens, fstop, focus = s.CAM(k); o.location, o.rotation_quaternion = pos, q; o.keyframe_insert('location', frame=k); o.keyframe_insert('rotation_quaternion', frame=k)
        q, pos, lens, fstop, focus = s.CAM(f); c.lens, c.dof.aperture_fstop, c.dof.focus_distance = lens, fstop / 10, focus
        s.pose(f); sc.frame_set(f)
        if a.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save), compress=True); break
        sc.render.filepath = os.path.abspath(out)[:-4] + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(os.path.abspath(out)[:-4] + '.part.exr', out); print('FRAME', f, round(time.time() - t0, 1), flush=True)
