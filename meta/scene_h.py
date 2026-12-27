"""Ad H's 3D shots: recordings standing up, no window around them.
    python3 scene_h.py <land.npz> <out dir> <copy|maya|face> --frames 0,30 [--scale .4 --spp 6 --threads 4 --no-blur]
    frames are the ad's own numbers. A frame that exists is skipped."""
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
    """The song with a message in it. One pass is 8 wide; the message's middle sits at .30 of it. Flat, its depth is the canvas's own."""
    W, D, FLAT, MID = 8., 5.5, 8. * 268.5 / 583 * math.log(19000 / 150) / math.log(200), (.30 - .5) * 8.

    def __init__(s, h, words, first):
        s.h, s.first = h, first; s.land = Land(h.shape[0], h.shape[1], 3 * s.W, s.D, .0085); s.u = (np.arange(h.shape[1]) + .5) / h.shape[1] * 24 - 8          # beats after the pass began
        w = cv2.GaussianBlur(np.clip((words - .25) / .3, 0, 1), (0, 0), sigmaX=2, sigmaY=.6); low = np.linspace(1, 0, len(h))[:, None] ** .8; s.words = w * 1.15; s.w = w; s.col = np.maximum(h, .84 * w * np.clip(words / .55, 0, 1))                     # ArtFreq FX draws both rows equally loud

    def lit(s, f, song=.42):
        """the message is lit, the song around it less; what sounds right now shines, and glows on for a moment"""
        t = (f - s.first) / BEAT - s.u; return (song * (1 - s.w) + s.words) * (1 + 1.7 * np.exp(-np.maximum(t, 0) / .6) * ss(-.10, .02, t))

    def tone(s): return np.clip((s.col - .10) / .80, 0, 1)

    def lie(s, up):
        """up: how high every column stands, 0 to 1"""
        z = s.h * s.amp * up; P = np.empty(s.h.shape + (3,), np.float32); at = s.land.cu.attributes['position'].data; at.foreach_get('vector', P.reshape(-1)); P[..., 2] = z + s.land.r; at.foreach_set('vector', P.ravel()); s.land.cu.update_tag()
        me = s.land.skin.data; q = np.empty((len(me.vertices), 3), np.float32); me.vertices.foreach_get('co', q.reshape(-1)); q = q.reshape(s.land.n, -1, 3); k = np.broadcast_to(up, s.h.shape)[:, ::2][:, :q.shape[1]]; q[..., 2] = np.where(q[..., 2] > 0, q[..., 2] * k, q[..., 2]) - .004; me.vertices.foreach_set('co', q.ravel()); me.update()


class Copy(Song):
    """One move: from between the letters, back and up, until the plain lies under the lens as flat as the plug-in draws it."""
    M, amp = Song.MID, 1.25
    CAM = Track((0, (M - .55, 3.95, .95), 14, 30, 3.1, 26, 7), (6, (M - .52, 3.93, .94), 13.6, 31, 3.2, 26, 7), (32, (M, 2.88, .40), 2, 53, 10.0, 34, 11), (50, (M, 2.62, .20), 0, 71, 10.5, 37, 13), (68, (M, 2.0, 0), 0, 90, 10.6, 40, 16), (80, (M, 2.0, 0), 0, 90, 10.6, 40, 16))

    def pose(s, f):
        k = float(ss(33, 66, f)); s.land.set(s.h, amp=s.amp, power=1.15 + .15 * k, taper=.02, light=(-.55, .30, .78), shade=.75 * (1 - k) + .15 * k, glow=s.lit(f, .42 + .25 * k), color_of=s.tone()); s.lie(1 - .985 * k)
        e = s.land.ob.parent; e.scale = (1, 1 + (s.FLAT / s.D - 1) * k, 1); e.location.y = (s.D - s.FLAT) * .42 * k


class Maya(Song):
    M, amp = Song.MID, 1.25
    CAM = Track((213, (M - .06, 1.90, .30), 0, 52, 8.8, 32, 11), (267, (M - .06, 1.94, .30), 0, 54, 7.9, 32, 11))

    def __init__(s, *a):
        super().__init__(*a); w = cv2.GaussianBlur(s.w, (0, 0), sigmaX=6, sigmaY=1.5); s.h = s.h * (.5 + .5 * np.clip(w * 1.4, 0, 1))          # the song stands half as high as the name: a kick in front of COPY hid two of its letters

    def pose(s, f):
        """jumps up on the drop, the first letters first, and settles at half its height: higher, the letters hide themselves"""
        u = np.maximum((f - 213 - 3.5 * np.clip((s.u - .2) / 4.4, 0, 1)) / 12, 0); up = 1 - np.exp(-5.2 * u) * np.cos(6.0 * u); up = up * (.52 + .48 * np.exp(-np.maximum(u - .35, 0) * 3.2))
        s.land.set(s.h, amp=s.amp, power=1.15, taper=.02, light=(-.55, .30, .78), glow=s.lit(f, .42) * (1 + 1.3 * math.exp(-max(0, f - 213) / 4)), color_of=s.tone()); s.lie(up)


class Face:
    """ArtFreq's own lines: nothing around them, because nothing else sounds in ArtFreq. How bright a line is, is the recording as it is;
    how high it stands is the recording without what is smaller than an eye, or the eyes would stand up like crowns."""
    W, D = 5.6, 9.2
    CAM = Track((360, (-1.20, 4.72, .75), 0, 76, 2.5, 30, 5), (366, (-1.195, 4.72, .75), 0, 76, 2.54, 30, 5), (403, (0, 4.05, .55), 0, 84, 9.9, 45, 12), (428, (0, 4.02, .55), 0, 85, 9.5, 45, 12))

    def __init__(s, h):
        s.h = h; s.land = Land(h.shape[0], h.shape[1], s.W, s.D, .0145); s.u = (np.arange(h.shape[1]) + .5) / h.shape[1]; k = lambda a, b: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (a, b))
        g = cv2.morphologyEx(cv2.morphologyEx(h, cv2.MORPH_OPEN, k(121, 23)), cv2.MORPH_CLOSE, k(61, 9)); v = np.linspace(0, 1, len(h))[:, None]; eyes = ss(.44, .47, v) * ss(.58, .55, v); x = np.abs(s.u - .5)[None]; eyes = eyes * ss(.10, .13, x) * ss(.44, .40, x)
        c = np.clip((h - .06) / .94, 0, 1); s.tone = np.where(c > .64, .64 + .6 * (c - .64), c)
        s.g = cv2.GaussianBlur((g * eyes + h * (1 - eyes)).astype(np.float32), (0, 0), sigmaX=6, sigmaY=1.1) * ss(0, .12, cv2.GaussianBlur(h, (0, 0), 3))

    def pose(s, f):
        g = .85
        for first in (-1.76, 2.24): t = (f - 360) / BEAT - (first + 2.68 * s.u); g = g + 1.0 * np.exp(-np.maximum(t, 0) / .5) * ss(-.12, .02, t)          # what sounds shines: the end of the pass in the window, then the next one
        s.land.set(s.g, amp=2.2, power=1.35, thick=np.clip(s.h / .05, 0, 1), light=(-.50, .42, .76), glow=g * ss(1, .95, (np.arange(len(s.h))[:, None] + .5) / len(s.h)), color_of=s.tone)


def build(land, shot):
    d = np.load(land); return Copy(d['copy'].astype(np.float32), d['copy_words'].astype(np.float32), 0) if shot == 'copy' else Maya(d['maya'].astype(np.float32), d['maya_words'].astype(np.float32), 213.333) if shot == 'maya' else Face(d['face'].astype(np.float32))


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
