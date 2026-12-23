"""The film, frame by frame: 450 frames at 30 fps, cut to 124 BPM.

    python3 shots.py --film <film.npz> --out <dir> [--frames 0-449] [--scale 1] [--spp 32] [--no-blur]

Beats (one = 14.516 frames):   0 the line   3 Density   5 Brush   6 it paints   8 Add image   10 Layers
11 the window comes apart   13 Play   14 one line, silence   15 DROP   17 the finger draws
19 the hand opens   23 back together   25 end card   31 end."""
import argparse, math, os, sys, time
import numpy as np, bpy, cv2
from mathutils import Matrix, Vector, Quaternion
from scipy.interpolate import PchipInterpolator
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo import X, Y, link, slab, lathe, plane
import rig
from ui3d import Window, N, lin, img, emission, picture_material, PLOT, KEYS
from ridges import Ridges, spectrum, STOPS

BEAT = 60 / 124 * 30
def fr(b): return b * BEAT
C = [0, 44, 73, 87, 116, 145, 160, 189, 203, 218, 276, 334, 363, 450]      # where shots begin
LINE1, DENSITY, KEY, BRUSHING, IMAGE, LAYERS, EXPLODE, PLAY, GAP, DRAW, OPENS, SNAP, CARD = range(13)
def U(u): return X(PLOT[0] + PLOT[2] * u)                                      # canvas 0..1 -> window units
def V(v): return Y(PLOT[1] + PLOT[3] * (1 - v))
STEPS = [fr(3.25), fr(3.75), fr(4.25), fr(4.75)]
LINE, TIP = .655, .25                                                          # the painted line: height, end


def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10)
def out(x, p=4): return 1 - (1 - clamp(x)) ** p
def into(x, p=3): return clamp(x) ** p
def back(x, s=1.6): x = clamp(x) - 1; return x * x * ((s + 1) * x + s) + 1
def mix(a, b, t): return a + (b - a) * t
def kick(t, decay=.30): b = t / BEAT; return math.exp(-(b % 1) / decay)


class Track:
    """Camera keys: frame, target (x, y, z), azimuth, elevation, distance, lens, f-stop, focus (x, y, z),
    roll. Azimuth 0 looks from the footer's side, elevation 90 straight down on the window."""
    def __init__(s, *keys):
        s.t = [k[0] for k in keys]; v = np.array([[*k[1], k[2], k[3], math.log(k[4]), math.log(k[5]), math.log(k[6]), *(k[7] if len(k) > 7 and k[7] else k[1]), k[8] if len(k) > 8 else 0] for k in keys], float)
        s.f = PchipInterpolator(s.t, v, axis=0) if len(keys) > 1 else (lambda t: v[0])

    def __call__(s, t):
        v = s.f(clamp(t, s.t[0], s.t[-1])); T = v[:3]; az, el = np.radians(v[3:5]); d, lens, fstop = np.exp(v[5:8])
        away = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)]); right = np.array([math.cos(az), math.sin(az), 0]); up = np.cross(away, right)
        r = math.radians(v[11]); right, up = right * math.cos(r) + up * math.sin(r), up * math.cos(r) - right * math.sin(r)
        pos = T + away * d; focus = abs(float((v[8:11] - pos) @ away))
        return Matrix(np.stack([right, up, away], 1).tolist()).to_quaternion(), pos, lens, fstop, focus


KNOB = (X(62), Y(661.5), .08); BRUSH = (X(72), Y(74), .03); ADD = (X(940), Y(74), .05); ROW = (X(975), Y(210), 0); PLAYKEY = (X(892), Y(662), 0); NAME = (X(905), Y(211), 0)
S = .1                                                                        # f-stops: the window is modelled 37 times life size
TRACKS = {
    LINE1: Track((-2, (U(.215), V(LINE) + .02, -.05), 80, 12.5, 1.08, 30, 26, (U(.13), V(LINE), -.06), 7), (22, (U(.150), V(LINE) + .015, -.05), 87, 11, 1.0, 30, 26, (U(.08), V(LINE), -.06), 2), (44, (U(.085), V(LINE), -.05), 95, 13, .95, 30, 26, (U(.02), V(LINE), -.06), -5)),
    DENSITY: Track((42, (KNOB[0] - .01, KNOB[1] + .12, .05), 26, 57, 2.7, 45, 16, KNOB), (50, (KNOB[0] - .06, KNOB[1] + .16, .05), 15, 50, 2.35, 45, 16, KNOB), (66, (KNOB[0] + .09, KNOB[1] + .34, .05), -5, 43, 2.45, 45, 16, KNOB), (73, (KNOB[0] + .15, KNOB[1] + .55, .05), -9, 41, 2.7, 45, 16, KNOB)),
    KEY: Track((72, (X(98), Y(56), 0), 24, 40, 3.15, 60, 9, BRUSH), (80, (X(94), Y(56), 0), 14, 43, 2.95, 60, 9, BRUSH), (84, (X(94), Y(57), 0), 11, 44, 2.9, 60, 9, BRUSH), (88, (X(94), Y(57.5), 0), 9, 44.5, 2.87, 60, 9, BRUSH)),
    BRUSHING: Track((86, (U(.02), V(LINE) + .5, 0), -26, 46, 1.55, 50, 6), (92, (U(.065), V(LINE) + .10, -.03), -30, 42, 1.36, 50, 6), (103, (U(.165), V(LINE) + .05, -.03), -36, 39, 1.26, 50, 6), (112, (U(.238), V(LINE) + .04, -.03), -41, 37, 1.22, 50, 6), (116, (U(.25), V(LINE) + .04, -.03), -43, 36, 1.24, 50, 6)),
    IMAGE: Track((115, (ADD[0] - .10, ADD[1] + .45, 0), -31, 41, 3.5, 60, 7, ADD), (122, (ADD[0] + .06, ADD[1] + .45, 0), -26, 43, 3.25, 60, 7, ADD), (131, (ADD[0] + .07, ADD[1] + .45, 0), -20, 45, 3.1, 60, 7, ADD), (145, (ADD[0] + .07, ADD[1] + .44, 0), -14, 46, 3.0, 60, 7, ADD)),
    LAYERS: Track((144, (NAME[0] + .22, NAME[1] + .02, 0), 30, 42, 1.75, 45, 6, NAME), (152, (NAME[0] + .15, NAME[1], 0), 22, 44, 1.60, 45, 6, NAME), (160, (NAME[0] + .14, NAME[1] - .02, 0), 15, 46, 1.55, 45, 6, NAME)),
    EXPLODE: Track((158, (3.2, .8, .3), -24, 46, 7.0, 45, 8, (3, .7, 1)), (173, (.1, .2, -.5), -34, 30, 37.0, 50, 8, (0, 0, -1)), (186, (.1, .2, -.5), -44, 28, 35.0, 50, 8, (0, 0, -1)), (189, (.5, .1, .2), -46, 28, 32.5, 50, 8, (0, 0, -1))),
    PLAY: Track((188, (PLAYKEY[0] - .35, PLAYKEY[1] - .30, 2.75), -34, 40, 3.2, 50, 7, (PLAYKEY[0], PLAYKEY[1] - .36, 3.12)), (194, (PLAYKEY[0] - .03, PLAYKEY[1] - .33, 2.72), -22, 43, 2.35, 50, 7, (PLAYKEY[0], PLAYKEY[1] - .36, 3.12)), (200, (PLAYKEY[0], PLAYKEY[1] - .36, 2.60), -16, 46, 2.0, 50, 7, (PLAYKEY[0], PLAYKEY[1] - .36, 2.57)), (203, (PLAYKEY[0], PLAYKEY[1] - .36, 2.58), -14, 46, 1.85, 50, 7, (PLAYKEY[0], PLAYKEY[1] - .36, 2.53))),
    GAP: Track((203, (U(.42), V(.45), .55), 0, 1.5, 11, 40, 8), (218, (U(.42), V(.45), .55), 0, 2.0, 10.6, 40, 8)),
    DRAW: Track((217.5, (U(.42), V(.45), 0), 0, 2.0, 10.4, 40, 11), (221, (U(.40), V(.55), .60), -10, 13, 9.2, 38, 11), (233, (U(.39), V(.44), .35), -42, 38, 8.0, 36, 11), (247, (U(.405), V(.53), .35), -24, 48, 5.7, 36, 11), (268, (U(.51), V(.52), .35), -15, 48, 7.3, 36, 11), (276, (U(.57), V(.53), .35), -8, 46, 7.3, 36, 11),
                (288, (U(.63), V(.59), .45), 5, 41, 6.8, 36, 11), (312, (U(.605), V(.59), .40), 19, 43, 6.6, 36, 11), (334, (U(.58), V(.635), .30), 30, 48, 6.8, 36, 11), (340, (U(.595), V(.585), .30), 29, 54, 7.8, 38, 12), (352, (.2, 1.4, .1), 9, 74, 29, 62, 14), (363, (0, 2.84, 0), 0, 90, 52.6, 85, 16), (366, (0, 2.84, 0), 0, 90, 51.2, 85, 16), (371, (0, 2.84, 0), 0, 90, 51.8, 85, 16), (450, (0, 2.84, 0), 0, 90, 50.2, 85, 16)),
}
for i in (OPENS, SNAP, CARD): TRACKS[i] = TRACKS[DRAW]                            # from the drop to the end the camera never cuts

# how far each layer travels: x, y, z, order
APART = {'back': (0, 0, -9.8, 0), 'screen': (0, 0, -7.0, 1), 'picture': (0, 0, -4.3, 2), 'pane': (0, 0, -1.6, 3), 'frame': (0, 0, 2.3, 4), 'footer': (0, -.34, 2.3, 4), 'inspector': (.34, 0, 2.3, 5), 'toolbar': (0, .24, 2.3, 5), 'header': (0, .50, 2.3, 6)}
KEYS_UP, KNOBS_UP = .4, .4
def pen(t): return clamp((t / BEAT - 15) / 8, .25, .5)                          # how far the line is drawn, and its shape: as in tools/hand_film.py
def wave(u): q = np.clip((u - .25) / .25, 0, 1.2); return LINE + .06 * np.sin(q * 4 * np.pi) * np.clip(q / .6, 0, 1) ** 1.2
RELIEF = 1.0                                                                   # how high the loudest line stands
ROUND = {'back': (0, 0, -.6, 0), 'footer': (0, -.30, -.10, 1), 'inspector': (.75, 0, .35, 2), 'toolbar': (0, .80, .55, 3), 'header': (0, 1.35, 1.15, 4)}     # round the hand
TILT = {'inspector': (0, -24), 'toolbar': (24, 0), 'header': (46, 0), 'footer': (-6, 0)}


class Film:
    def __init__(s, a):
        s.sc = sc = rig.reset(); rig.render_setup(sc, a.scale, a.spp, blur=a.blur); sc.cycles_curves.shape = 'THICK_LINEAR'; bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
        s.w = w = Window(); w.state('line'); c = w.coll
        w.keys['brush-key'] = slab('key-brush-key', (54.5, 62.5, 35.5, 23.5), -.02, .045, [w.panel, w.edge], (5,) * 4, .012, coll=c); w.keys['brush-key'].parent = w.groups['toolbar']
        d = np.load(a.film); s.frames = list(d['frames']); s.h = d['h']
        s.ridges = Ridges(s.h.shape[1], s.h.shape[2], w.groups['picture'], c)
        s.bundle = Ridges(26, 420, w.groups['picture'], c, z=-.074, radius=.012, skin=False, rect=PLOT); s.bundle.ob.name = 'bundle'
        ring = lathe('ring', [(.066, 0), (.0685, .003), (.071, 0), (.0685, -.003), (.066, 0)], [emission('ring', (1, 1, 1), 2.6)], steps=96, coll=c); ring.parent = w.groups['picture']; s.ring = ring
        cam = bpy.data.cameras.new('cam'); s.cam = link(bpy.data.objects.new('cam', cam)); sc.camera = s.cam; s.cam.rotation_mode = 'QUATERNION'
        cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 36; cam.clip_start = .01; cam.clip_end = 300; cam.dof.use_dof = True; cam.dof.aperture_blades = 9
        s.lights = {n: s.softbox(n) for n in ('key', 'rim', 'top', 'fill', 'sheen', 'edge')}
        glassy = [w.pane, w.screen]                                              # polished: a studio lamp would burn in them, so they get a lamp of their own
        for n, l in s.lights.items():
            r = bpy.data.collections.new(n + '-on'); l.light_linking.receiver_collection = r
            for o in glassy: r.objects.link(o)
            if n != 'sheen': r.objects.link(s.ridges.skin)                       # the drawing is lit by itself alone
            for o in r.collection_objects: o.light_linking.link_state = 'INCLUDE' if n == 'sheen' else 'EXCLUDE'
        s.head = link(bpy.data.objects.new('playhead', bpy.data.meshes.new('playhead')), c); q = .008; s.head.data.from_pydata([(-q, V(0), 0), (q, V(0), 0), (q, V(1), 0), (-q, V(1), 0)], [], [(0, 1, 2, 3)]); s.head.data.materials.append(emission('playhead', lin('fff6dc'), 2.2)); s.head.parent = w.groups['picture']
        me = bpy.data.meshes.new('floor'); me.from_pydata([(-40, -3.67, -14), (40, -3.67, -14), (40, -3.67, 90), (-40, -3.67, 90)], [], [(3, 2, 1, 0)]); k = N('floor'); fr_ = k.n('ShaderNodeBsdfGlossy', {'Color': (.34, .34, .38), 'Roughness': .10}); there = k.n('ShaderNodeMixShader', {0: 1., 1: k.n('ShaderNodeBsdfTransparent', {}), 2: fr_}); me.materials.append(k.done(there)); s.floor = link(bpy.data.objects.new('floor', me), c); s.floor_node = fr_; s.floor_mix = there
        s.sheets = []                                                            # what lies on each sheet while the window is apart
        for n, g, z in (('hand', 'pane', -.004), ('word', 'screen', -.080)):
            m = picture_material('sheet-' + n, img(f'sheet-{n}.png'), 1.0); Window.decal(m); o = plane('sheet-' + n, PLOT, z, m, c, own_uv=True); o.parent = w.groups[g]; s.sheets.append((o, m.node_tree.nodes['power'].outputs[0]))
        s.canvas_nodes(); s.world(); s.blur = a.blur

    def canvas_nodes(s):
        """The canvas can fade from one picture to another, and glows where the playhead is."""
        t = s.w.screen_mat.node_tree; n, l = t.nodes, t.links; a = n['picture']; p = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); b = n.new('ShaderNodeTexImage'); b.interpolation = 'Cubic'; b.extension = 'CLIP'; b.image = img('screen-final.png'); uv = a.inputs[0].links[0].from_socket; l.new(uv, b.inputs[0])
        m = n.new('ShaderNodeMix'); m.data_type = 'RGBA'; ra = [x for x in m.inputs if x.type == 'RGBA']; l.new(a.outputs[0], ra[0]); l.new(b.outputs[0], ra[1]); l.new(next(x for x in m.outputs if x.type == 'RGBA'), p.inputs['Emission Color']); s.fade = m.inputs[0]; s.fade.default_value = 0
        def f(op, x, y=None):
            k = n.new('ShaderNodeMath'); k.operation = op
            for i, v in enumerate((x, y)):
                if v is None: continue
                if isinstance(v, (int, float)): k.inputs[i].default_value = v
                else: l.new(v, k.inputs[i])
            return k.outputs[0]
        sx = n.new('ShaderNodeSeparateXYZ'); l.new(uv, sx.inputs[0]); h = n.new('ShaderNodeValue'); g = n.new('ShaderNodeValue'); s.flare = (h.outputs[0], g.outputs[0]); g.outputs[0].default_value = 0; d = f('SUBTRACT', h.outputs[0], sx.outputs[0])
        near = f('POWER', f('MAXIMUM', f('SUBTRACT', 1.0, f('ADD', f('MULTIPLY', f('MAXIMUM', d, 0.0), 1 / .11), f('MULTIPLY', f('MAXIMUM', f('MULTIPLY', d, -1.0), 0.0), 1 / .018))), 0.0), 1.6)   # a trail behind it, little in front
        l.new(f('MULTIPLY', n['power'].outputs[0], f('ADD', 1.0, f('MULTIPLY', near, g.outputs[0]))), p.inputs['Emission Strength'])

    def softbox(s, name):
        """An area light that is brightest in the middle, as a softbox is (its reflection has no hard edge)."""
        l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.use_nodes = True; t = l.node_tree; t.nodes.clear()
        g, sp, o, e = (t.nodes.new(n) for n in ('ShaderNodeNewGeometry', 'ShaderNodeSeparateXYZ', 'ShaderNodeOutputLight', 'ShaderNodeEmission')); t.links.new(g.outputs['Parametric'], sp.inputs[0]); fs = []
        for i, p in ((0, 1.5), (1, .8)):
            a = t.nodes.new('ShaderNodeMath'); a.operation = 'MULTIPLY'; a.inputs[1].default_value = math.pi; t.links.new(sp.outputs[i], a.inputs[0])
            b = t.nodes.new('ShaderNodeMath'); b.operation = 'SINE'; t.links.new(a.outputs[0], b.inputs[0]); q = t.nodes.new('ShaderNodeMath'); q.operation = 'POWER'; q.inputs[1].default_value = p; t.links.new(b.outputs[0], q.inputs[0]); fs.append(q)
        m = t.nodes.new('ShaderNodeMath'); m.operation = 'MULTIPLY'; t.links.new(fs[0].outputs[0], m.inputs[0]); t.links.new(fs[1].outputs[0], m.inputs[1]); t.links.new(m.outputs[0], e.inputs[1]); t.links.new(e.outputs[0], o.inputs[0])
        ob = link(bpy.data.objects.new(name, l)); ob.visible_camera = False; ob.rotation_mode = 'QUATERNION'; return ob

    def light(s, name, loc=None, to=(0, 0, 0), size=(1, 6), power=0, color=(1, 1, 1), roll=0):
        o = s.lights[name]; o.hide_render = power <= 0
        if power > 0: o.location = loc; o.rotation_quaternion = (Vector(to) - Vector(loc)).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(roll)); o.data.size, o.data.size_y = size; o.data.energy = power; o.data.color = color

    def world(s):
        """A dark studio with one soft glow behind the product, seen by the camera only as a backdrop."""
        w = bpy.data.worlds['w']; t = w.node_tree; t.nodes.clear(); n = lambda k: t.nodes.new(k)
        tc, dot, pw, mul, em, base, add, o = n('ShaderNodeTexCoord'), n('ShaderNodeVectorMath'), n('ShaderNodeMath'), n('ShaderNodeMath'), n('ShaderNodeBackground'), n('ShaderNodeBackground'), n('ShaderNodeAddShader'), n('ShaderNodeOutputWorld')
        dot.operation = 'DOT_PRODUCT'; pw.operation = 'POWER'; mul.operation = 'MULTIPLY'; cl = n('ShaderNodeMath'); cl.operation = 'MAXIMUM'; cl.inputs[1].default_value = 0
        t.links.new(tc.outputs['Generated'], dot.inputs[0]); t.links.new(dot.outputs['Value'], cl.inputs[0]); t.links.new(cl.outputs[0], pw.inputs[0]); t.links.new(pw.outputs[0], mul.inputs[0]); t.links.new(mul.outputs[0], em.inputs[1])
        t.links.new(em.outputs[0], add.inputs[0]); t.links.new(base.outputs[0], add.inputs[1]); t.links.new(add.outputs[0], o.inputs[0]); base.inputs[0].default_value = (.30, .34, .6, 1); base.inputs[1].default_value = .006
        s.sky = dict(dir=dot, power=pw, amount=mul, color=em, base=base)

    def glow(s, direction, amount, color=(.42, .16, .30), power=7, base=.006):
        v = Vector(direction).normalized(); s.sky['dir'].inputs[1].default_value = v; s.sky['power'].inputs[1].default_value = power; s.sky['amount'].inputs[1].default_value = amount
        s.sky['color'].inputs[0].default_value = (*color, 1); s.sky['base'].inputs[1].default_value = base

    # ---- what moves within a frame (evaluated twice per frame for motion blur) ----
    def shot(s, t): return max(i for i, a in enumerate(C[:-1]) if t >= a)

    def move(s, f, t, at):
        """Place everything that moves for time t, as a key at frame `at`. f decides the shot."""
        i = s.shot(f); q, pos, lens, fstop, focus = TRACKS[i](t); c = s.cam; k = kick(t)
        if DRAW <= i <= OPENS: pos = pos + np.array([0, -.05, .02]) * k * (2.5 if t < fr(19) else 1)      # the kick is felt in the camera
        if i == CARD: pos = pos - np.array([0, .25, 0]) * math.exp(-(t - C[CARD]) / 3)                            # the slam jolts it
        c.location = pos; c.rotation_quaternion = q; c.data.lens = lens; c.data.dof.aperture_fstop = fstop / 10; c.data.dof.focus_distance = focus
        for p in ('location', 'rotation_quaternion'): c.keyframe_insert(p, frame=at)
        c.data.keyframe_insert('lens', frame=at); c.data.dof.keyframe_insert('focus_distance', frame=at)
        for g, e in s.w.groups.items():
            x, tilt = s.apart(g, i, t); e.location = x; e.rotation_euler = tilt; e.keyframe_insert('location', frame=at); e.keyframe_insert('rotation_euler', frame=at)
        def press(t0, down=3, up=8, depth=.035): return -depth * (out((t - t0) / down, 2) if t < t0 + down else 1 - out((t - t0 - down) / up, 3))
        up = lambda px: out((t - C[EXPLODE] - 6 - px / 1120 * 4) / 16, 4) * (1 + .10 * clamp((t - 175) / 30)) if i in (EXPLODE, PLAY) else 0
        for name, o in s.w.keys.items():
            z = KEYS_UP * up(KEYS[name][0][0] if name in KEYS else 54) + (press(73.6, 2.4) if name == 'brush-key' else press(128) if name == 'add-image' else 0)
            if i == PLAY and name == 'preview': z = .60 * (1 - clamp((t - 195) / 5) ** 2) - .045 * out((t - 200) / 1.5, 2)      # it falls, and seats on the beat
            o.location.z = z; o.keyframe_insert('location', index=2, frame=at)
        for n, k3 in s.w.knobs.items(): k3.root.location.z = KNOBS_UP * up(k3.root.location.x * 100 + 560); k3.root.keyframe_insert('location', index=2, frame=at)
        s.head.location = (U(((t / BEAT - 15) / 8) % 1), 0, -.066); s.head.keyframe_insert('location', frame=at)
        # Density: 16 -> 256 lines, doubled on every eighth
        n = sum(back((t - a) / 5, 1.2) for a in STEPS) / 4; s.prop = 2 / 3 * n; s.w.knobs['density'].cap.rotation_euler.z = -(math.pi * 1.25 + s.prop * math.pi * 1.5); s.w.knobs['density'].cap.keyframe_insert('rotation_euler', index=2, frame=at)
        s.ring.location = (U(s.brush(t)), V(LINE), .012); s.ring.keyframe_insert('location', frame=at)

    def brush(s, t): q = clamp((t - 87) / 26); return mix(.03, TIP, .6 * q + .4 * ease(q))

    def apart(s, g, i, t):
        """Where a layer of the window is: (offset, tilt)."""
        z = (0., 0., 0.); r = (0., 0., 0.)
        if i in (EXPLODE, PLAY):
            x, y, d, n = APART[g]; e = out((t - C[EXPLODE] - n * 1.4) / 15, 4) * (1 + .10 * clamp((t - 175) / 30)); z = (x * e, y * e, d * e)
        elif i in (DRAW, OPENS, SNAP) and g in ROUND:
            x, y, d, n = ROUND[g]; q = t - fr(15) - n * .7                      # the drop throws the layers off; they hang there, and slam back at the end
            e = out(q / 9, 3) * (1 + .10 * clamp(q / 40)) if q > 0 else 0
            if g in ('header', 'toolbar'): far = 1 + 2.6 * ease((t - 252) / 24); y *= far; d *= far   # out of the way of the words
            e += .035 * kick(t) * (i != SNAP)
            if i == SNAP: e *= 1 - into((t - 343 - (4 - n) * 1.4) / (C[CARD] - 343 - (4 - n) * 1.4), 6)
            z = (x * e, y * e, d * e); a, b = TILT.get(g, (0, 0)); r = (math.radians(a) * e, math.radians(b) * e, 0)
        elif i == CARD:                                                     # the slam: a hair of overshoot, then still
            q = math.exp(-(t - C[CARD]) / 2.2) * math.sin((t - C[CARD]) * 1.5) * .018; n = ROUND.get(g, (0, 0, 0, 0))[3]; z = (0, 0, -q * n)
        return z, r

    # ---- what is set once per frame ----
    def heights(s, f):
        i = min(range(len(s.frames)), key=lambda j: abs(s.frames[j] - f)); h = cv2.GaussianBlur(s.h[i].astype(np.float32) / 60000, (0, 0), sigmaX=2.2, sigmaY=.01)
        m = h.max(1)                                                           # a line that covers two rows sounds in one of them
        for j in range(1, 24):
            if m[j] < .5 * min(m[j - 1], m[j + 1]): h[j] = (h[j - 1] + h[j + 1]) / 2
        u = (np.arange(h.shape[1]) + .5) / h.shape[1]; v = (np.arange(h.shape[0])[:, None] + .5) / h.shape[0]
        e = pen(f); near = (np.abs(u - e - .012) < .016) & (np.abs(v - wave(np.array(e))) < .035); s.touch = float(h[near].max()) if near.any() else .6      # how high the fingertip is where the line ends
        h[(u < e + .001) & (np.abs(v - wave(np.minimum(u, e))) < .055)] = 0                  # the painted line is drawn as one line, see tube_set
        k = 1 - ease((f - 277) / 6)
        if k > 0:                                                              # a depth picture ends in a wall: round the fingertip, near the tip only
            px = 7.64 / h.shape[1]; H = int(round(7.64 / 1.654 / px)); big = cv2.resize(h, (h.shape[1], H), interpolation=cv2.INTER_LINEAR)
            d = cv2.GaussianBlur(cv2.distanceTransform((big > .3).astype(np.uint8), cv2.DIST_L2, 5), (0, 0), 2) * px
            q = np.clip(d / .17, 0, 1); dome = np.sqrt(1 - (1 - q) ** 2)
            far = np.hypot(u * 7.64 - e * 7.64, (np.arange(H)[:, None] + .5) * px - float(wave(np.array(e))) * 7.64 / 1.654)
            h *= cv2.resize((1 - k * (1 - np.clip((far - .12) / .75, 0, 1) ** .8) * (1 - dome)).astype(np.float32), (h.shape[1], h.shape[0]), interpolation=cv2.INTER_AREA)
            s.touch += (.35 - s.touch) * k                                     # steady: read from the rows it would jump up and down
        return h

    def amp(s, t):
        b = t / BEAT
        if t < C[DRAW]: return 0.
        a = back((t - fr(15)) / 13, 2.0) * RELIEF
        if b >= 19: a *= 1 + .24 * (1 - math.exp(-(b - 19) / .25)) * math.exp(-max(0, b - 19.6) / 1.2)
        a *= 1 + .035 * kick(t) * (b >= 16)
        return a * (1 - ease((t - C[SNAP] - 1) / 15))

    def bundle_set(s, lines, end, power=2.2, z=0., wave=0., side=0., waves=60., phase=0., start=0., tip=0., fat=1., at=LINE, half=.0125):
        """The painted line as ArtFreq draws it with `lines` lines: those that run through the paint."""
        b = s.bundle; u = np.linspace(0, 1, b.m); P = np.zeros((b.n, b.m, 3), np.float32); R = np.zeros((b.n, b.m), np.float32); G = np.zeros((b.n, b.m, 3), np.float32)
        k0 = int(lines * at); rows = [k for k in range(k0 - 14, k0 + 15) if abs((k + .5) / lines - at) < half][:b.n]
        if not rows: rows = [min(range(int(lines)), key=lambda k: abs((k + .5) / lines - at))]
        gap = 4.62 / lines; rad = min(.0105, gap * .30) * fat
        for j, k in enumerate(rows):
            v = (k + .5) / lines; q = np.clip(1 - (abs(v - at) / (half * 1.08)) ** 2, .15, 1); x = start + (end - start) * u
            P[j, :, 0] = U(0) + 7.64 * x; env = np.sin(np.pi * np.clip(x / max(end, 1e-3), 0, 1)) ** .5 * np.sin(x * waves - phase); P[j, :, 1] = V(v) + side * env; P[j, :, 2] = b.z + z + wave * env      # the wave travels
            R[j] = rad * np.clip((end - x) / .003 + .25, 0, 1); hot = spectrum(np.array(q * .93))
            G[j] = hot * power * (.4 + .6 * q) * (1 + tip * np.exp(-((x - end) / .02) ** 2))[:, None]
        for a, v, ty in (('position', P, 'vector'), ('radius', R, 'value'), ('glow', G, 'vector')): b.cu.attributes[a].data.foreach_set(ty, v.ravel())
        b.cu.update_tag()

    def tube_set(s, t, a, power, glow):
        """The painted line once the drawing stands up: one tube of light, from the canvas's edge to the finger."""
        b = s.bundle; end = pen(t) + .010 * (1 - ease((t - 277) / 6)); x = np.linspace(0, end, b.m); dip = np.clip(1 - (end - x) / .13, 0, 1); P = np.zeros((b.n, b.m, 3), np.float32); R = np.zeros((b.n, b.m), np.float32); G = np.zeros((b.n, b.m, 3), np.float32)
        P[..., 0] = U(0) + 7.64 * x; P[..., 1] = V(wave(np.minimum(x, pen(t)))); P[..., 2] = b.z + a * (.63 + (clamp(s.touch, .2, .75) - .63) * dip * dip * (3 - 2 * dip)); R[0] = mix(.024, .0155, ease((t - 218) / 9)); hot = spectrum(np.array(mix(1., .84, clamp((t - 219) / 6)) * .93)); G[0] = hot * power * np.interp(x, (np.arange(len(glow)) + .5) / len(glow), glow)[:, None]
        for k, v, ty in (('position', P, 'vector'), ('radius', R, 'value'), ('glow', G, 'vector')): b.cu.attributes[k].data.foreach_set(ty, v.ravel())
        b.cu.update_tag()

    def set(s, f):
        w = s.w; i = s.shot(f); t = float(f); hero = DRAW <= i <= SNAP; b = t / BEAT; rows = [w.keys['brush-key'], w.keys['select-key']]
        late = i == SNAP and t >= 354                                           # the relief is flat again: from here it is the canvas's own picture
        s.ridges.ob.hide_render = not hero or t >= 352; s.ridges.skin.hide_render = not hero or t >= 346
        on = lambda a: .5 + .5 * out((t - a) / 3, 2) + .6 * (t >= a) * math.exp(-max(t - a, 0) / 4)              # the sheets light up one after another
        s.bundle.ob.hide_render = i == PLAY or t >= 352; s.ring.hide_render = i != BRUSHING; s.head.hide_render = i < DRAW; s.floor.hide_render = t < 358
        s.floor_node.inputs[0].default_value = (*[v * ease((t - 358) / 8) for v in (.34, .34, .38)], 1); s.floor_mix.inputs[0].default_value = ease((t - 357) / 5)      # the camera is under the floor until 357
        w.state('brush' if i in (KEY, BRUSHING) else 'line' if t < 152 else 'final'); rows[0].hide_render = i not in (KEY, BRUSHING); rows[1].hide_render = i in (KEY, BRUSHING, PLAY, GAP)
        w.picture('screen-final.png' if late or i == CARD else 'screen-grid.png'); s.fade.default_value = ease((t - 345.5) / 6.5) if i == SNAP and not late else 0  # while the drawing stands up in 3D, the canvas under it is bare
        mine = (s.ridges.ob, s.ridges.skin, s.bundle.ob, s.ring, s.head, *rows)
        for g, e in w.groups.items():
            for o in e.children_recursive:
                if o not in mine: o.hide_render = i == GAP or (i == PLAY and o not in (w.footer, w.keys['preview']))
        for (o, p), a, k in zip(s.sheets, (167, 174), (3.4, 2.0)): o.hide_render = i != EXPLODE; p.default_value = k * on(a)
        w.pane.hide_render = i in (GAP, PLAY, DRAW, OPENS, SNAP)
        ph = ((b - 15) / 8) % 1; hit = math.exp(-(t - C[CARD]) / 4) if i == CARD else 0
        w.screen_mat.node_tree.nodes['power'].outputs[0].default_value = {BRUSHING: 5.0, LINE1: 6.0}.get(i, (1.35 + 2.15 * hit) * (1 + .15 * kick(t) * (t > 372)) if i == CARD else mix(2.4, 1.35, ease((t - 343) / 10)) if i == SNAP else 2.4)
        s.flare[0].default_value = (44 + 764 * ph) / 824; s.flare[1].default_value = .8 * (i == CARD)
        played = clamp((t - 200) / .5) if i == PLAY else 0; dark = 1 - clamp((t - 201) / 1.6) if i == PLAY else 1
        for m in (w.panel, w.plate): m.node_tree.nodes['glow'].outputs[0].default_value = {CARD: 2.4, EXPLODE: 1.7}.get(i, 1.0) * (1 + 4 * played * (m is w.panel)) * dark
        w.panel.node_tree.nodes['tint'].outputs[0].default_value = (*[mix(1, x, played) for x in (1.0, .52, .12)], 1)
        for o, m in s.w.rims: o.hide_render = i != EXPLODE; m.node_tree.nodes['emission'].inputs[1].default_value = 2.4 * out((t - 162) / 12)
        # Density
        step = round(clamp(s.prop if i == DENSITY else (0 if i == LINE1 else 2 / 3)) * 48)
        if i != DENSITY: w.knobs['density'].set(step / 48)
        for j, m in enumerate(w.knobs['density'].leds): m.node_tree.nodes['power'].outputs[0].default_value = clamp((s.prop if i == DENSITY else step / 48) * 12 - j + 1.0) if step else 0.
        w.dens_mat.node_tree.nodes['picture'].image = img(f'density/{step:03d}.png'); lines = round(16 * 64 ** (step / 48))
        # the drawing
        if i == LINE1:                                                         # plucked on every beat, and the wave runs towards us
            a = .075 if t < BEAT else .055; a = .014 + (a - .014) * math.exp(-(t % BEAT) / 6); s.bundle_set(16, .42, 4.6, side=a, wave=.16 * a, waves=75, phase=2 * math.pi * t / BEAT - 1.2)
        elif i == DENSITY: hit = max([0.] + [math.exp(-(t - a) / 4) for a in STEPS if t >= a]); s.bundle_set(lines, 1.0, 2.6 * (1 + hit), at=.16, half=.05)
        elif i in (KEY, BRUSHING): s.bundle_set(256, s.brush(t) if i == BRUSHING else .03, 2.2, tip=2.0 if i == BRUSHING else 0)
        elif i == EXPLODE: s.bundle_set(256, .94, 2.6 * on(170), start=.06, fat=2.2)
        elif i in (IMAGE, LAYERS, PLAY): s.bundle_set(256, TIP, 2.4)
        elif i == GAP: s.bundle_set(16, 1.0, 3.0, z=.55, wave=.95 * math.exp(-(t - C[GAP]) / 5) * clamp((217 - t) / 3), waves=44, phase=(t - C[GAP]) * .5, fat=2.3)
        elif hero:
            h = s.heights(f); a = s.amp(t); v = (s.heights(min(f + 1, C[CARD])) * s.amp(t + 1) - s.heights(f - 1) * s.amp(t - 1)) / 2 * 30
            u = (np.arange(s.ridges.m) + .5) / s.ridges.m; near = np.exp(-((u - ph) / .011) ** 2); trail = np.where(u < ph, np.exp(-(ph - u) / .045), 0)   # the sound playing now
            flare = 1 + 1.1 * near + .55 * trail; h2 = h + .045 * (near + .4 * trail) * (h > .1); ring = 0 * h; soft = 1.
            if 279 <= t <= 286: v = np.maximum(v, 0)                           # a row the fingers have left must not smear upwards
            if C[OPENS] <= t < 298: rr = np.hypot((u - .664) * 1.654, (np.arange(len(h))[:, None] + .5) / len(h) - .42) - .30 - .40 * (b - 19); body = cv2.dilate((h > .32).astype(np.uint8), np.ones((9, 41), np.uint8)) > 0; low = (np.arange(len(h))[:, None] < .24 * len(h)) & (body.any(0) & (u > .5)); ring = (np.abs(rr) < .06) & (h < .30) & (h > .01) & ~body & ~low      # the wave that leaves the hand: light, hardly any height
            if C[OPENS] <= t < 298:                                            # it goes dark softly before the wrist and before the painted line, and is flat where it is dark
                vv = (np.arange(len(h))[:, None] + .5) / len(h); wrist = (vv < .24) * np.clip((u - .40) / .10, 0, 1); line = (u < pen(t) + .04) * np.clip(1 - (np.abs(vv - wave(np.minimum(u, pen(t)))) - .05) / .06, 0, 1)
                soft = (1 - wrist) * (1 - line); soft = soft * soft * (3 - 2 * soft); h2 = np.where((np.abs(rr) < .07) & (h < .30) & ~body & ~ring, 0, h2)
            col = mix(np.clip((h2 - .10) / .80, 0, 1), h2, ease((t - 338) / 10)); col = np.where(ring, .80 * math.exp(-max(0, t - C[OPENS]) / 12) * np.clip(h2 / .16, 0, 1) * soft, col); h2 = np.where(ring, h2 * .12 * soft, h2)
            power = 1.5 + .9 * kick(t) + 6.0 * math.exp(-(t - C[DRAW]) / 4.5); s.tube_set(t, a, (2.1 + .5 * kick(t)) * (1 - ease((t - 345.5) / 6.5)), np.broadcast_to(flare, h.shape)[0]); glow = np.broadcast_to(flare, h.shape) * (1 + 3.0 * (t >= C[OPENS]) * math.exp(-(t - C[OPENS]) / 8) * (h2 < .5))      # the flash is the hand's, the line keeps its light
            s.ridges.set(h2, amp=a, power=power * (1 - ease((t - 345.5) / 6.5)), vel=v / max(a, 1e-3), taper=.035 if t < C[OPENS] else .01, thick=np.full(h.shape, 1 - .97 * ease((t - 346.5) / 5), np.float32), color_of=col, glow=glow, light=(-.55 + .5 * math.sin((t - 218) / 60), .30, .78))
        s.lamps(i, t)

    def rake(s, name, i, t, a, b, power, el=0, dist=8., size=(1.4, 6), color=(1, 1, 1), to=None, roll=0):
        """A softbox where the camera would see it if the window were a mirror, swept from a to b degrees
        round that place while the shot runs: the light rakes across the metal."""
        v = TRACKS[i].f(clamp(t, TRACKS[i].t[0], TRACKS[i].t[-1])); T = v[:3] if to is None else np.array(to); az = math.radians(v[3] + mix(a, b, clamp((t - C[i]) / (C[i + 1] - C[i])))); e = math.radians(clamp(v[4] + el, 4, 88))
        s.light(name, T + dist * np.array([-math.sin(az) * math.cos(e), math.cos(az) * math.cos(e), math.sin(e)]), T, size, power, color, roll)

    def lamps(s, i, t):
        L = s.light; k = kick(t); cold = (.82, .88, 1)
        for n in s.lights: L(n)
        s.glow((0, 1, -.1), 0)
        if i == LINE1: s.rake('sheen', i, t, -40, 20, 7, dist=6, size=(3.0, 7), el=2, color=(.72, .78, 1), roll=28); s.rake('key', i, t, -10, 10, 220, dist=6, size=(5, 1), el=25); s.glow((-1, .1, .10), .05, (.30, .16, .5), 9)
        elif i == DENSITY: s.rake('key', i, t, -34, 22, 520); s.rake('rim', i, t, 60, 70, 190, el=-15, color=cold); L('top', (-5, -6.4, 4), (-4.9, -3, 0), (3, .8), 45); s.rake('sheen', i, t, 18, 34, 18, size=(2.4, 6)); s.glow((-.2, 1, .05), .05, (.42, .16, .30), 9)
        elif i == KEY: s.rake('key', i, t, -22, -5, 520); s.rake('rim', i, t, -80, -70, 170, el=-15, color=cold); s.rake('sheen', i, t, -30, 30, 12)
        elif i == BRUSHING: s.rake('key', i, t, 30, -20, 300); s.rake('rim', i, t, -75, -65, 120, el=-10, color=cold); s.rake('sheen', i, t, 34, -4, 9, size=(3.0, 5), el=-14, roll=24); s.glow((.6, 1, 0), .03)
        elif i == IMAGE:                                                       # pressed, and something bright lands on the canvas
            q = out((t - 130.6) / 5, 2) * (1 - .35 * clamp((t - 135) / 5)); s.rake('key', i, t, 30, 12, 480); s.rake('rim', i, t, 75, 65, 190, el=-15, color=cold); s.rake('fill', i, t, -44, -14, 900 * q + .01, el=-6, size=(4, 5), color=(1, .29, .055)); s.rake('sheen', i, t, -30, 30, 12)
        elif i == LAYERS:                                                      # its layer is switched on
            q = .4 * ease((t - 143) / 3) + .6 * out((t - 151.5) / 3, 2); s.rake('key', i, t, 30, 14, 380 * (1 - .4 * q), size=(1.6, 7)); s.rake('rim', i, t, 70, 60, 170, el=-15, color=cold); s.rake('fill', i, t, -26, 6, 900 * q + .01, el=-4, size=(2.6, 5), color=(1, .29, .055)); s.rake('sheen', i, t, -30, 30, 12)
        elif i == EXPLODE:
            s.rake('key', i, t, -22, 14, 15000, dist=30, size=(9, 26), to=(0, 0, -1)); s.rake('sheen', i, t, 24, 40, 500, dist=30, size=(8, 24), to=(0, 0, -1)); L('rim', (10, -13, 5), (0, 0, -2), (3, 16), 5200, cold); L('top', (-14, -6, 2), (0, 0, -2), (3, 16), 5200); L('fill', (0, 0, -6.0), (0, 0, 5), (8.5, 5.0), 900, (1, .40, .13))
            s.glow((.6, 1, -.24), .15, (.40, .15, .32), 16)
        elif i == PLAY:                                                        # one key, pressed: light bursts from under it, then nothing
            hit = clamp((t - 200) / .5); off = 1 - clamp((t - 201) / 1.6); f = s.w.groups['footer'].location; p = (PLAYKEY[0], PLAYKEY[1] + f[1], f[2])
            s.rake('key', i, t, -26, 6, 620 * off, dist=8, size=(2.0, 9)); s.rake('rim', i, t, 74, 62, 200 * off, el=-15, color=cold); L('top', (p[0] - 5, p[1] - 3, p[2] + 2.2), p, (2, 8), 200 * off); L('fill', (p[0], p[1] - .02, p[2] + .035) if not hit else (p[0] + .11, p[1] + .12, p[2] + .45), (p[0], p[1], p[2] + 9) if not hit else p, (.40, .40), 2.2 if not hit else 20 * off, (1, .42, .14)); s.glow((.45, 1, -.55), .07 * off, (.40, .17, .34), 6)
        elif i == GAP: s.glow((0, 1, .02), .010, (.5, .2, .2), 30, base=.0012)
        else:                                                                  # from the drop to the end: the drop's light turns into the studio's
            z = ease((t - 336) / 12); u = 1 + 2.2 * math.exp(-(t - C[DRAW]) / 6); hit = 1 + 2.5 * math.exp(-(t - C[CARD]) / 4) * (i == CARD); g = 1.7 * (1 - .41 * ease((t - C[CARD]) / 14)) * hit; a = ease((t - 384) / 60); M = lambda p, q: tuple(mix(x, y, z) for x, y in zip(p, q))
            L('key', M((-8.5, 6, 4.5), (-9 + 18 * a, 5, 7)), M((-.5, 0, .4), (-3 + 6 * a, 0, 0)), M((1.4, 10), (1.8, 10)), mix(620 * u, 1100 * g, z)); L('rim', M((8.5, 5, 3), (9, 5, 5)), M((-.5, 0, .4), (0, 0, 0)), M((1.4, 10), (1.5, 9)), mix(520 * u, 700 * g, z), cold)
            L('top', M((0, 7.5, 5), (0, 7, 9)), M((0, .5, 0), (0, 0, 0)), M((9, 1.2), (10, 2.5)), mix(300 * u, 1300 * g, z)); L('sheen', M((2 - 5 * clamp((t - 270) / 60), 9, 7), (-7 + 14 * a, 3, 24)), (0, 0, 0), M((1.8, 8), (2.5, 14)), mix(26 * u, 30 * min(g, 2), z))
            if i == CARD: L('fill', (0, -6.5, 3.2), (0, -3.0, 0), (10, 1.2), 260); L('edge', (0, 9, .6), (0, 3.6, -.1), (11, .8), 420, cold)
            else: L('fill', (U(.5), -.3, 2.2), (U(.5), 0, 0), (3.4, 3.6), (70 + 30 * k) * u * (1 - z), (1, .40, .14))
            if t < 346: az = math.radians(float(TRACKS[DRAW].f(clamp(t, 217.5, 450))[3])); s.glow((-math.sin(az), math.cos(az), mix(-.05, -.35, ease((t - 218) / 10))), (.060 + .055 * k) * (1 + 1.2 * math.exp(-(t - C[DRAW]) / 5)) * (1 - ease((t - 336) / 10)), (.50, .13, .24), 12)
            else: s.glow((0, .05, -1), .10 * ease((t - 346) / 12) * min(hit, 2), (.44, .15, .28), 55)

    def frame(s, f):
        for o in [s.cam, s.cam.data, s.ring, s.head, s.w.knobs['density'].cap, *[k.root for k in s.w.knobs.values()], *s.w.groups.values(), *s.w.keys.values()]: o.animation_data_clear()
        s.sc.frame_set(f)
        for at in ((f - .25, f + .25) if s.blur else (f,)): s.move(f, at, at)
        s.move(f, f, f); s.set(f); s.sc.frame_set(f)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--film', required=True); p.add_argument('--out', required=True); p.add_argument('--frames', default='0-449'); p.add_argument('--scale', type=float, default=1); p.add_argument('--spp', type=int, default=32); p.add_argument('--no-blur', dest='blur', action='store_false'); p.add_argument('--redo', action='store_true')
    a = p.parse_args(); os.makedirs(a.out, exist_ok=True); fs = []
    for part in a.frames.split(','):
        r = part.split('-'); step = 1
        if ':' in r[-1]: r[-1], step = r[-1].split(':')
        fs += range(int(r[0]), int(r[-1]) + 1, int(step))
    film = Film(a)
    for f in fs:
        path = f'{a.out}/{f:04d}.exr'
        if os.path.exists(path) and not a.redo: continue
        t0 = time.time(); film.frame(f); film.sc.render.filepath = path[:-4] + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(path[:-4] + '.part.exr', path); print('FRAME', f, round(time.time() - t0, 1), flush=True)
