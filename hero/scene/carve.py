"""Ad F, the slow one: 929 frames at 30 fps, 64 beats at 124 BPM, two cuts.

    python3 carve.py --passes ../f/passes.npz --out <dir> [--frames 0-928] [--scale 1] [--spp 14] [--no-blur]

Beats (one = 14.516 frames):  0 the face in the song   8 ArtFreq: a line is painted and played   16 a picture is dropped in and played
24 ArtFreq FX: the song runs through it   32 DROP, Carve + Draw: the picture goes into the song, the camera stands still
38.5 - 64 the film shows the plug-in's own window instead, filmed (tools/adreel --takes f-type, laid in by tools/comp.py --window);
the scenes for those beats are still here, but frames after 561 are not used.
All that stands up is a recording: how loud each frequency was at each moment (tools/landscapes.py)."""
import argparse, math, os, sys, time
import numpy as np, bpy, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../tools']
from mathutils import Vector, Quaternion
from geo import X, Y, link, lathe, plane
import rig
from ui3d import Window, N, lin, img, emission, picture_material, PLOT
from fx_window import FXWindow, PLOT as FXPLOT, CANVAS, at as fxat, fade_nodes
from ridges import Ridges, spectrum
from shots import Film, Track, BEAT, fr, clamp, ease, out, into, back, mix, kick, U, V
from melody import line as melody

C = [0, 116, 232, 348, 465, 581, 697, 813, 929]
HOOK, LINE, FACE, SONG, CARVE, DRAW, RISE, CARD = range(8); LAST = 928
LINES = 248
Z = 1.35                                                               # how much bigger ArtFreq FX's window is modelled
def UF(u): return Z * X(FXPLOT[0] + FXPLOT[2] * u)
def VF(v): return Z * Y(FXPLOT[1] + FXPLOT[3] * (1 - v))
def B(b): return b * BEAT
FALL = (3.2, 3.0), (3.2, 3.0)                                                   # how far above and behind its place the picture starts
SHEET = {'main': (.285, .715, .085, .975), 'fx': (.330, .670, .075, .930)}                # the part of the canvas the picture's sheet covers
def brush(b): return clamp((b - 8 + .85) / 8, 0, 1.0)
def head(b): return (b / 8) % 1
def on_line(u): return (U(u), V(float(melody(u))), .1)
MID, FMID = (U(.5), V(.5), .2), (UF(.5), VF(.5), .3)
_hook = Track((-2, (UF(.5), VF(.60), .55), -30, 19, 5.3, 36, 10), (40, (UF(.5), VF(.64), .48), -18, 26, 6.1, 36, 11), (84, (UF(.5), VF(.72), .35), -3, 35, 7.4, 36, 11), (118, (UF(.5), VF(.76), .30), 6, 39, 8.2, 36, 11))
_main = Track((114, (U(.13), V(.665), .1), -19, 35, 5.5, 36, 10), (150, (U(.31), V(.68), .1), -18, 36, 5.4, 36, 10), (185, (U(.55), V(.71), .1), -16, 38, 5.5, 36, 10), (206, (U(.68), V(.70), .3), -20, 38, 5.6, 36, 11), (232, (U(.5), V(.66), .2), -12, 47, 8.8, 36, 12), (252, (U(.47), V(.66), .2), -10, 45, 8.0, 36, 11), (290, (U(.49), V(.66), .35), 6, 39, 6.7, 36, 11), (348, (U(.42), V(.64), .40), 26, 31, 6.2, 36, 11))
_fx = Track((346, (0, 2.15, 0), 0, 90, 45, 85, 16), (371, (0, 2.15, 0), 0, 89.6, 44.6, 85, 16), (402, (UF(.42), VF(.90), .25), -9, 56, 12.5, 48, 13), (432, (UF(.50), VF(.84), .30), -13, 39, 8.6, 36, 12), (462, (UF(.43), VF(.80), .25), 0, 43, 8.9, 36, 12), (500, (UF(.42), VF(.79), .2), 3, 46, 8.8, 36, 11), (535, (UF(.42), VF(.82), .15), 7, 49, 8.2, 36, 10), (568, (UF(.42), VF(.83), .25), 10, 44, 7.8, 36, 12), (592, (UF(.42), VF(.80), .32), 11, 41, 7.5, 36, 12),
            (632, (UF(.45), VF(.75), .40), 18, 34, 6.8, 36, 11), (690, (UF(.40), VF(.75), .45), 28, 26, 7.2, 36, 10), (735, (UF(.5), VF(.70), .42), 14, 32, 6.6, 36, 11), (775, (UF(.5), VF(.74), .3), 3, 58, 14, 48, 12), (806, (0, 2.5, 0), 0, 88, 42, 85, 16), (813, (0, 2.62, 0), 0, 90, 44.5, 85, 16), (820, (0, 2.62, 0), 0, 90, 45, 85, 16), (929, (0, 2.62, 0), 0, 90, 45, 85, 16))
_a = [float(q) for q in _fx.f(465)]
_still = Track((465, _a[:3], _a[3], _a[4], *[math.exp(q) for q in _a[5:8]]), (500, (UF(.5), VF(.80), .25), 0, 43, 8.9, 36, 12), (600, (UF(.5), VF(.80), .25), 0, 43, 8.9, 36, 12))          # it settles on the face, and stays
TRACKS = {HOOK: _hook, LINE: _main, FACE: _main, SONG: _fx, CARVE: _still, DRAW: _fx, RISE: _fx, CARD: _fx}


class Carve(Film):
    def __init__(s, a):
        s.sc = sc = rig.reset(); rig.render_setup(sc, a.scale, a.spp, blur=a.blur); sc.cycles.adaptive_min_samples = a.low; sc.cycles.adaptive_threshold = a.noise; sc.cycles_curves.shape = 'THICK_LINEAR'; bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'; s.blur = a.blur
        d = np.load(a.passes); s.p = {k: d[k].astype(np.float32) if d[k].ndim == 1 else cv2.resize(d[k].astype(np.float32), (960, LINES), interpolation=cv2.INTER_CUBIC) for k in d.files}; n, m = s.p['hook'].shape; s.uu = (np.arange(m) + .5) / m
        s.w = w = Window(); w.state('f-line'); s.main = fade_nodes(w.screen_mat, 'screen-f-grid.png'); w.knobs['density'].set(2 / 3); s.fx = FXWindow(scale=Z)
        w.pane.hide_render = True; next(n for n in w.screen_mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Roughness'].default_value = .07          # the canvas mirrors by itself: a pane over it doubles the time a frame takes
        for g in ('screen', 'picture'): w.groups[g].location.z = .05                       # nearer to the frame's edge, or it hides the numbers along the bottom
        s.rm = Ridges(n, m, w.groups['picture'], w.coll, radius=.0062); s.rf = Ridges(n, m, s.fx.groups['relief'], s.fx.coll, radius=.0043, rect=FXPLOT)
        for r in (s.rm, s.rf): q = next(n for n in r.skin_mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs; q['Roughness'].default_value = .6; q['Specular IOR Level'].default_value = .2          # or the playhead's light glints on the steep black sides
        s.rm.ob.visible_glossy = False; st = s.fx.b.copy(); s.fx.strip.data.materials[0] = st; s.strip_glow = st.node_tree.nodes['glow'].outputs[0]
        s.tube = Ridges(40, 700, w.groups['picture'], w.coll, z=-.074, radius=.012, skin=False)
        s.scan_m, s.scan_f = s.scan(n, w.groups['picture'], w.coll), s.scan(n, s.fx.groups['relief'], s.fx.coll)
        ring = lathe('ring', [(.066, 0), (.0685, .003), (.071, 0), (.0685, -.003), (.066, 0)], [emission('ring', (1, 1, 1), 2.6)], steps=96, coll=w.coll); ring.parent = w.groups['picture']; s.ring = ring
        s.veil = {k: s.flat(k, p) for k, p in (('a', 'screen-fx-song.png'), ('b', 'screen-fx-draw.png'))}
        s.photo_m, s.photo_f = s.photo('main', PLOT, w.groups['picture'], w.coll), s.photo('fx', FXPLOT, s.fx.groups['relief'], s.fx.coll)
        s.mask = cv2.resize(cv2.imread(HERE + '/../assets/tex/pic-fx.png', 0).astype(np.float32) / 255, (m, n), interpolation=cv2.INTER_AREA)[::-1]
        cam = bpy.data.cameras.new('cam'); s.cam = link(bpy.data.objects.new('cam', cam)); sc.camera = s.cam; s.cam.rotation_mode = 'QUATERNION'
        cam.sensor_fit = 'VERTICAL'; cam.sensor_height = 36; cam.clip_start = .01; cam.clip_end = 300; cam.dof.use_dof = True; cam.dof.aperture_blades = 9
        s.lights = {n: s.softbox(n) for n in ('key', 'rim', 'top', 'fill', 'sheen', 'edge')}; glassy = [w.pane, w.screen, *s.fx.pane.values(), *s.fx.screen.values()]
        for n, l in s.lights.items():
            r = bpy.data.collections.new(n + '-on'); l.light_linking.receiver_collection = r
            for o in glassy: r.objects.link(o)
            if n != 'sheen': r.objects.link(s.rm.skin); r.objects.link(s.rf.skin)          # what stands up is lit by itself alone
            for o in r.collection_objects: o.light_linking.link_state = 'INCLUDE' if n == 'sheen' else 'EXCLUDE'
        s.world(); s.animated = [s.cam, s.cam.data, s.ring, s.scan_m, s.scan_f, s.photo_m[0], s.photo_f[0], *s.fx.groups.values(), *s.fx.modes.values()]

    def flat(s, c, file):
        """The canvas as the window itself shows it, laid over the landscape: left of `edge` what has sounded, right of it the empty grid. Taken away from the left up to `gone`."""
        k = N('veil-' + c); v = {}; uv = k.n('ShaderNodeUVMap', uv_map='UVMap').outputs[0]; pic = [k.n('ShaderNodeTexImage', {'Vector': uv}, image=img(f), interpolation='Cubic', extension='CLIP').outputs[0] for f in ('screen-fx-grid.png', file)]
        for n in ('fade', 'edge', 'lit', 'gone'): v[n] = k.n('ShaderNodeValue').outputs[0]
        ux = k.n('ShaderNodeSeparateXYZ', {0: uv}).outputs[0]; left = k.math('MULTIPLY', k.math('SUBTRACT', v['edge'], ux), 700., clamp=True); m = k.n('ShaderNodeMix', {0: left}); m.data_type = 'RGBA'; q = [x for x in m.inputs if x.type == 'RGBA']; [k.t.links.new(a, b) for a, b in zip(pic, q)]; k.t.links.new(left, m.inputs[0])
        mx = k.n('ShaderNodeMixShader', {0: k.math('MULTIPLY', v['fade'], k.math('MULTIPLY', k.math('SUBTRACT', ux, v['gone']), 30., clamp=True))}); k.t.links.new(k.n('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[1]); e = k.n('ShaderNodeEmission', {'Strength': v['lit']}); k.t.links.new(next(x for x in m.outputs if x.type == 'RGBA'), e.inputs[0]); k.t.links.new(e.outputs[0], mx.inputs[2])
        o = plane('veil-' + c, fxat(*CANVAS[c]['screen']), -.052, k.done(mx), s.fx.coll, own_uv=True); o.parent = s.fx.groups['canvas-' + c]; return o, v

    def scan(s, n, parent, coll):
        """The playhead: a line of light across the canvas, as high at every frequency as the sound is right now."""
        cu = bpy.data.hair_curves.new('scan'); cu.add_curves([n]); cu.attributes.new('radius', 'FLOAT', 'POINT'); o = link(bpy.data.objects.new('scan', cu), coll); o.parent = parent; cu.materials.append(emission('scan', lin('fff6dc'), 3.0)); return o

    def scan_set(s, o, r, h, a, rad=.010, lift=.012):
        P = np.zeros((r.n, 3), np.float32); P[:, 1] = r.y; P[:, 2] = r.z + a * h + lift; o.data.attributes['position'].data.foreach_set('vector', P.ravel()); o.data.attributes['radius'].data.foreach_set('value', np.full(r.n, rad, np.float32)); o.data.update_tag()

    def photo(s, name, rect, parent, coll):
        """The picture itself, a sheet of light: it falls onto the canvas; the playhead uses it up from the left."""
        k = N('photo-' + name); uv = k.n('ShaderNodeUVMap', uv_map='UVMap').outputs[0]; pic = k.n('ShaderNodeTexImage', {'Vector': uv}, image=img(f'sheet-{name}.png'), interpolation='Cubic', extension='CLIP').outputs[0]; sx = k.n('ShaderNodeSeparateXYZ', {0: uv}).outputs
        x0, x1, y0, y1 = SHEET[name]; asp = rect[2] / rect[3]; edge = k.n('ShaderNodeValue'); edge.outputs[0].default_value = -1; power = k.n('ShaderNodeValue'); inside = k.math('MINIMUM', k.math('MINIMUM', k.math('SUBTRACT', sx[0], x0), k.math('SUBTRACT', x1, sx[0])), k.math('DIVIDE', k.math('MINIMUM', k.math('SUBTRACT', sx[1], y0), k.math('SUBTRACT', y1, sx[1])), asp))
        there = k.math('MULTIPLY', k.math('MULTIPLY', inside, 900., clamp=True), k.math('MULTIPLY', k.math('SUBTRACT', sx[0], edge.outputs[0]), 60., clamp=True)); rim = k.math('SUBTRACT', 1.0, k.math('MULTIPLY', k.math('SUBTRACT', inside, .0030), 900., clamp=True)); tone = k.math('POWER', k.n('ShaderNodeSeparateColor', {0: pic}).outputs[0], 1.25)
        light = k.math('MULTIPLY', k.math('MAXIMUM', k.math('MULTIPLY', rim, .9), k.math('ADD', tone, .012)), power.outputs[0]); e = k.n('ShaderNodeEmission', {'Color': (1., .955, .90), 'Strength': light}); mx = k.n('ShaderNodeMixShader', {0: k.math('MULTIPLY', there, k.math('MAXIMUM', .99, k.math('MULTIPLY', k.math('ADD', tone, rim), 6., clamp=True)))}); k.t.links.new(k.n('ShaderNodeBsdfTransparent').outputs[0], mx.inputs[1]); k.t.links.new(e.outputs[0], mx.inputs[2])
        o = plane('photo-' + name, rect, 0, k.done(mx), coll, own_uv=True); o.parent = parent; return o, power.outputs[0], edge.outputs[0]

    def shot(s, t): return max(i for i, a in enumerate(C[:-1]) if t >= a)
    def beat(s, i, t): return min(max(t / BEAT, 8 * i), 7.999 if i == HOOK else 64)             # the cut comes up to half a frame before its beat

    # ---- sound as height ----
    def terrain(s, t, i):
        """(heights, light, playhead 0..1) of ArtFreq FX's canvas: the pass that plays, and what is left of the one before."""
        b = s.beat(i, t); p = head(b); u = s.uu; none = 0 * s.p['song']
        if b < 8: return s.p['hook'], np.ones_like(u), p
        now, was = {3: ('song', None), 4: ('drop', 'song'), 5: ('draw', 'drop'), 6: ('draw2', 'draw')}.get(int(b // 8), ('draw2', 'draw2')); now = s.p[now]; was = s.p[was] if was else none
        if b >= 56: return now, np.ones_like(u), p
        q = np.clip((p - u) / .022, 0, 1) - 1; new = q * q * (2.6 * q + 1.6) + 1; old = np.clip((u - p) / .045, 0, 1); old = old * old * (3 - 2 * old)
        rest = ease((b - 53) / .6); new, old = mix(new * (u < p), 1. * (u < p), rest), mix(old * (u >= p), 1. * (u >= p), rest)      # at the end the playhead goes, and closes its gap
        return now * new + was * old, np.where(u < p, 1., mix(.42 + .4 * np.clip(1 - (b % 8) * 2, 0, 1), 1., rest)), p

    def amp(s, t):
        b = t / BEAT; a = .74 * (1 + .05 * kick(t) * (b < 8 or 32 <= b < 54)); return a * (1 - ease((b - 52.2) / 2.2)) * (ease((b - 26.3) / 2.2) if 20 <= b < 32 else 1)

    def picture_at(s, ob, b, land, top, up, back):
        """Where the falling picture is: it comes in over the top of the frame and lands on the beat."""
        q = 1 - into((b - land + 1.6) / 1.6, 1.7) if b < land else 0; ob.location.y = back * q; ob.location.z = top + up * q

    # ---- what moves within a frame ----
    def move(s, f, t, at):
        i = s.shot(f); q, pos, lens, fstop, focus = TRACKS[i](t); c = s.cam; b = s.beat(i, t); key = lambda o, p: o.keyframe_insert(p, frame=at)
        if i in (HOOK, DRAW) or (i == RISE and b < 53): pos = pos + np.array([0, -.03, .012]) * kick(t) * (1 + 2.2 * math.exp(-(b - 32) * 1.2) * (b >= 32))
        c.location = pos; c.rotation_quaternion = q; c.data.lens = lens; c.data.dof.aperture_fstop = fstop / 10; c.data.dof.focus_distance = focus
        for p in ('location', 'rotation_quaternion'): key(c, p)
        key(c.data, 'lens'); c.data.dof.keyframe_insert('focus_distance', frame=at)
        g = s.fx.groups; lay = 1. if i == HOOK or b >= 33 else ease((b - 32) / .9); s.fx.layout(lay)
        for n in ('relief', 'canvas-a', 'canvas-b', 'strip'): key(g[n], 'location'); key(g[n], 'scale')
        e = 1. if i == HOOK else out((b - 26.4) / 2.4, 3) * (1 - ease((b - 53.2) / 2.5)); e += .02 * kick(t) * (0 < e and b >= 32 and b < 53)          # the bar with the modes stands up behind the canvas
        g['header'].location = (0, .74 * e, -1.02 * e); g['header'].rotation_euler = (math.radians(56) * e, 0, 0); g['strip'].location.y += 0
        for p in ('location', 'rotation_euler'): key(g['header'], p)
        down = lambda t0: -.05 * (out((t - t0) / 3, 2) if t < t0 + 3 else 1 - out((t - t0 - 3) / 8, 3)); s.fx.modes['draw'].location.z = down(B(31.86)) if b >= 31.86 else 0; key(s.fx.modes['draw'], 'location')
        u = head(b); s.scan_m.location.x = U(u); s.scan_f.location.x = s.rf.x[0] + (s.rf.x[-1] - s.rf.x[0]) * u; key(s.scan_m, 'location'); key(s.scan_f, 'location')
        x = brush(b); s.ring.location = (U(x), V(float(melody(x))), .012); key(s.ring, 'location')
        s.picture_at(s.photo_m[0], b, 16, -.06, *FALL[0]); s.picture_at(s.photo_f[0], b, 32, .78, *FALL[1]); key(s.photo_m[0], 'location'); key(s.photo_f[0], 'location')

    # ---- what is set once per frame ----
    def set(s, f):
        i = s.shot(f); t = float(f); b = s.beat(i, t); fx = i not in (LINE, FACE); s.w.coll.hide_render = fx; s.fx.coll.hide_render = not fx; k = kick(t); u = s.uu
        if fx: s.set_fx(i, t, b, k, u)
        else: s.set_main(i, t, b, k, u)
        s.lamps(i, t)

    def set_fx(s, i, t, b, k, u):
        h, light, p = s.terrain(t, i); a = s.amp(t); t0, t1 = max(t - 1, C[HOOK if i == HOOK else SONG]), t + 1; v = (s.terrain(t1, s.shot(min(t1, LAST)) if i != HOOK else i)[0] * s.amp(t1) - s.terrain(t0, s.shot(t0))[0] * s.amp(t0)) / 2 * 30; v = np.clip(v, -12, 12); flat = ease((b - 53.9) / 1.25)
        near = np.exp(-((u - p) / .010) ** 2); trail = np.where(u < p, np.exp(-(p - u) / .05), 0); face = 0.
        if i in (HOOK, RISE) or b >= 32: face = s.mask > .05; face = cv2.GaussianBlur(face.astype(np.float32), (0, 0), sigmaX=6, sigmaY=1.2) * (1 if i in (HOOK, RISE) else (u < p))
        glow = np.broadcast_to(light * (1 + 1.0 * near + .7 * trail), h.shape) * (.80 + .75 * face)
        s.rf.ob.hide_render = s.rf.skin.hide_render = b >= 55.3
        if b < 55.3: s.rf.set(h, amp=max(a, 1e-3), power=(1.30 + .45 * k * (b < 8 or b >= 32) + 2.2 * math.exp(-max(b - 32, 0) * 1.6) * (b >= 32)), vel=v / max(a, 1e-3), taper=.02, glow=glow.astype(np.float32), light=(-.55, .30, .78))
        j = min(int(p * len(u)), len(u) - 1); now = {0: 'hook', 3: 'song', 4: 'drop', 5: 'draw'}.get(int(b // 8), 'draw2'); lie = s.p[now] if i != HOOK else cv2.GaussianBlur(cv2.dilate(s.p[now][:, max(j - 6, 0):j + 7].max(1).reshape(-1, 1), np.ones((25, 1), np.uint8)), (0, 0), sigmaX=1, sigmaY=6) + .05; s.scan_set(s.scan_f, s.rf, cv2.GaussianBlur(lie, (0, 0), 1.2)[:, j] if i != HOOK else lie[:, 0], a, .010 * (1 - ease((b - 53) / .6)), .012 + (.03 * (1 - ease((b - 25.7) / 1.2)) if i == SONG else 0)); s.scan_f.hide_render = b >= 53.6
        for n in 'ab': q = s.fx.nodes[n]; q['fade'].default_value = 0.
        q = s.fx.nodes['b']; q['fade'].default_value = float(b >= 55.3); q['power'].default_value = 1.35 + 1.6 * math.exp(-(b - 56) * 2.2) * (b >= 56) if b >= 55.3 else 1.6; 
        for n, on, e, g in (('a', float(i == SONG and b < 26.9), (40 + 652 * p) / 700, mix(0, .42, ease((b - 25.6) / 1.3)) if b > 25.6 else -1), ('b', flat * (b < 55.3), 2., -1)): o, v_ = s.veil[n]; v_['gone'].default_value = g; o.hide_render = on <= 0; v_['fade'].default_value = on; v_['edge'].default_value = e; v_['lit'].default_value = 1.35; s.fx.nodes['a']['power'].default_value = 1.6
        for n in 'ab': s.fx.pane[n].hide_render = True
        up = 1.0 if b >= 32 else .75; o, power, edge = s.photo_f; o.hide_render = not 30.4 <= b < 38.2; power.default_value = 1.15 * up * (1 + 2.5 * math.exp(-max(b - 32, 0) * 3) * (b >= 32)); edge.default_value = p if b >= 32 else -1
        for m in (s.fx.a, s.fx.b): m.node_tree.nodes['glow'].outputs[0].default_value = 2.2 if i == CARD else 1.5
        s.strip_glow.default_value = mix(.35, 1.5 if i != CARD else 2.2, ease((b - 52.6) / 1.4))          # the hills stand in front of these labels: dim until they lie down

    def set_main(s, i, t, b, k, u):
        w = s.w; w.state('f-line' if b < 15.98 else 'f-face'); x, p = brush(b), head(b); m = s.main; m['second'].image = img('screen-f-grid.png'); m['fade'].default_value = 0; m['soft'].default_value = 60.
        s.ring.hide_render = b >= 15.2; s.scan_m.hide_render = False; o, power, edge = s.photo_m; o.hide_render = not 14.4 <= b < 18.2; power.default_value = 1.3; x0, x1 = SHEET['main'][:2]; edge.default_value = x0 + (x1 - x0 + .02) * ease((b - 17) / 1.2) if b >= 17 else -1
        def su(q): return (44 + 764 * q) / 824                              # canvas 0..1 -> the screen's picture
        if i == LINE:                                                         # the paint shows up to the brush: grid everywhere, then what is painted
            m['first'].image = m['second'].image = img('screen-f-grid.png'); m['edge'].default_value = -1; m['power'].default_value = 2.0; s.rm.ob.hide_render = s.rm.skin.hide_render = True; s.tube.ob.hide_render = False; s.tube_line(b, x, p, k); s.scan_set(s.scan_m, s.rm, 0 * s.rm.y, 0, .008)
        else:
            m['first'].image = img('screen-f-face.png'); m['edge'].default_value = su(p); m['power'].default_value = .62 + 2.6 * math.exp(-(b - 17) * 2.2) * (b >= 17); s.tube.ob.hide_render = True; s.rm.ob.hide_render = s.rm.skin.hide_render = False; a = .95
            def H(tt): z = head(s.beat(FACE, tt)) if tt < C[SONG] else 1.; q = np.clip((z - u) / .03, 0, 1) - 1; return s.p['face'] * (q * q * (2.6 * q + 1.6) + 1) * (u < z)
            h = H(t); v = np.clip((H(t + 1) - H(max(t - 1, C[FACE]))) / 2 * 30, -12, 12); near = np.exp(-((u - p) / .010) ** 2); trail = np.where(u < p, np.exp(-(p - u) / .06), 0)
            s.rm.set(h, amp=a, power=1.55 + .25 * k, vel=v, taper=.03, glow=np.broadcast_to(1 + 1.1 * near + .8 * trail, h.shape).astype(np.float32), light=(-.55 + .4 * math.sin((t - 232) / 50), .30, .78)); j = min(int(p * len(u)), len(u) - 1); s.scan_set(s.scan_m, s.rm, s.p['face'][:, j], a)

    def tube_line(s, b, x, p, k):
        """The painted line: flat and dim where it waits, standing and bright where it has sounded, ringing where it sounds now."""
        r = s.tube; q = np.linspace(0, max(x, 1e-3), r.m); P = np.zeros((r.n, r.m, 3), np.float32); R = np.zeros((r.n, r.m), np.float32); G = np.zeros((r.n, r.m, 3), np.float32); up = np.clip((p - q) / .035, 0, 1); up = up * up * (3 - 2 * up); down = 1 - np.array([ease((b - 14.4 - 1.1 * v) / .5) for v in q]); thin = 1 - np.array([ease((b - 14.7 - 1.1 * v) / .5) for v in q]); up = up * down
        loud = np.interp(q, s.uu, s.p['line']) / s.p['line'].max(); near = np.exp(-((q - p) / .012) ** 2); trail = np.where(q < p, np.exp(-(p - q) / .16), 0); half = r.n // 2
        for j in range(5):                                                    # the sines that run through the paint, ringing against each other
            c = (j - 2) / 2; P[j, :, 0] = U(0) + 7.64 * q; P[j, :, 1] = V(melody(q)) + .021 * c * (1 - .3 * up) + .010 * np.sin(q * 190 + j * 1.9 - b * 5) * trail; P[j, :, 2] = r.z + .46 * up * loud * (1 + .25 * trail) + .014 * np.sin(q * 240 + j * 2.3 - b * 6) * trail
            R[j] = (.0125 if j == 2 else .0075) * (1 + .5 * near) * thin; G[j] = (1 - ease((b - 15.1) / .75)) * spectrum(np.array(.86 - .10 * abs(c))) * (mix(.9, 1.7, up) + 2.6 * near + 1.1 * trail)[:, None]
        for j in range(5, r.n):                                               # and the light that falls from it to the canvas
            d = (j - 4) / (r.n - 4); P[j] = P[2]; P[j, :, 2] = r.z + (P[2, :, 2] - r.z) * (1 - d); R[j] = .0042 * up; G[j] = spectrum(np.array(.70 - .42 * d)) * ((.95 * (1 - d) ** 1.3) * up * (1 + 1.2 * trail))[:, None]
        for a, v, ty in (('position', P, 'vector'), ('radius', R, 'value'), ('glow', G, 'vector'), ('velocity', 0 * P, 'vector')): r.cu.attributes[a].data.foreach_set(ty, v.astype(np.float32).ravel())
        r.cu.update_tag()

    def lamps(s, i, t):
        L = s.light; k = kick(t); cold = (.82, .88, 1); b = s.beat(i, t)
        for n in s.lights: L(n)
        v = TRACKS[i].f(clamp(t, TRACKS[i].t[0], TRACKS[i].t[-1])); T, az, el = v[:3], v[3], v[4]
        def seen(name, daz, el, dist, size, power, color=(1, 1, 1), roll=0):  # a softbox where the camera would see it if the window were a mirror
            a, e = math.radians(az + daz), math.radians(clamp(el, 4, 88)); L(name, T + dist * np.array([-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)]), T, size, power, color, roll)
        z = ease((b - 53) / 3) if i != SONG else 1 - ease((b - 25.6) / 2.6); flash = 1 + 2.2 * math.exp(-max(b - 32, 0) * 1.4) * (32 <= b < 40)
        if i in (LINE, FACE):
            seen('key', mix(30, -16, (b - 8) / 16), el, 8, (1.6, 7), 420); seen('rim', -72, el - 12, 8, (1.4, 6), 150, cold); seen('sheen', mix(38, -20, (b - 8) / 16), el - 6, 7, (3.0, 6), 6, roll=22); L('top', (0, 7, 4), (0, 2.5, 0), (9, 1.2), 160)
        else:
            q = 1 - z; swing = 9 * math.sin(b / 5)
            if q > .01: L('key', (-8, 5.5 + swing * .2, 4.5), (-.5, 0, .4), (1.4, 10), 620 * q * flash); L('rim', (8, 4.5, 3), (0, 0, .4), (1.2, 9), 300 * q * flash, cold); L('top', (0, 8.5, 6.5), (0, 2.6, .6), (9, 1.4), 330 * q); L('fill', (UF(.5), -.3, 2.2), (UF(.5), 0, 0), (4.4, 3.2), (55 + 26 * k) * q * flash, (1, .40, .14)); L('sheen', (2, 9, 7), (0, 0, 0), (2, 8), 30 * q)
            if z > .01:
                e = .5; g = 1.0 * (1 + 1.6 * math.exp(-(b - 56) * 2.4) * (b >= 56)) * z; L('key', (-9 + 18 * e, 5, 7), (-3 + 6 * e, 0, 0), (1.8, 10), 1050 * g); L('rim', (9, 5, 5), (0, 0, 0), (1.4, 9), 420 * g, cold); L('top', (0, 7, 9), (0, 0, 0), (10, 2.5), 1150 * g); L('sheen', (-7 + 14 * e, 3, 24), (0, 0, 0), (3, 9), 160 * z); L('fill', (0, -6, 3.2), (0, -2.2, 0), (9, 1.2), 230 * g); L('edge', (0, 8, .6), (0, 2.6, -.1), (10, .8), 380 * g, cold)
        a = math.radians(az); warm = (.046 + .05 * k * (b < 8 or b >= 32)) * (1 + .5 * math.exp(-max(b - 32, 0)) * (b >= 32))
        low = math.radians(mix(math.degrees(math.atan(.8 * math.tan(math.radians(clamp(el - 14, 0, 80))))), 87, z)); s.glow((-math.sin(a) * math.cos(low), math.cos(a) * math.cos(low), -math.sin(low)), mix(warm, .10, z), (.215, .215, .235), mix(12, 55, z ** 3))

    def frame(s, f):
        for o in s.animated: o.animation_data_clear()
        s.sc.frame_set(f); hidden = None
        for at in ((f - .25, f + .25) if s.blur else (f,)): s.move(f, at, at)
        s.move(f, f, f); s.set(f); s.sc.frame_set(f)


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--passes', default=HERE + '/../f/passes.npz'); p.add_argument('--out', required=True); p.add_argument('--frames', default=f'0-{LAST}'); p.add_argument('--scale', type=float, default=1); p.add_argument('--spp', type=int, default=14); p.add_argument('--low', type=int, default=14, help='samples every pixel gets'); p.add_argument('--noise', type=float, default=.05); p.add_argument('--no-blur', dest='blur', action='store_false'); p.add_argument('--redo', action='store_true')
    a = p.parse_args(); os.makedirs(a.out, exist_ok=True); fs = []
    for part in a.frames.split(','):
        r = part.split('-'); step = 1
        if ':' in r[-1]: r[-1], step = r[-1].split(':')
        fs += range(int(r[0]), int(r[-1]) + 1, int(step))
    film = Carve(a)
    for f in fs:
        path = f'{a.out}/{f:04d}.exr'
        if os.path.exists(path) and not a.redo: continue
        t0 = time.time(); film.frame(f); film.sc.render.filepath = path[:-4] + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(path[:-4] + '.part.exr', path); print('FRAME', f, round(time.time() - t0, 1), flush=True)
