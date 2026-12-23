"""The ArtFreq window as an object: every plate, key, knob and LED sits exactly where the plug-in's
own window has it (takes/e-ui-empty-parts.json), and carries that window's own pixels."""
import json, math, os
import bpy
import numpy as np
from geo import X, Y, W, H, slab, plane, lathe, arc_bar, link

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, '..', 'assets', 'tex')
HEAT = ['a23084', 'd2466c', 'f0683f', 'f9a13a', 'fce7a0']          # src/ui/Ember.cpp, heat()
KNOB_START, KNOB_END = math.pi * 1.25, math.pi * 2.75               # src/ui/Ember.h
LEDS = 13


def lin(hexa):
    c = [int(hexa[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in c)


def heat(t):
    s = [lin(h) for h in HEAT]; t = max(0, min(1, t)) * (len(s) - 1); i = min(int(t), len(s) - 2); f = t - i
    return tuple(a + (b - a) * f for a, b in zip(s[i], s[i + 1]))


class N:
    """A node tree, tersely."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()
        s.out = s.n('ShaderNodeOutputMaterial')
    def n(s, typ, inputs=None, **kw):
        nd = s.t.nodes.new(typ)
        for k, v in kw.items(): setattr(nd, k, v)
        for k, v in (inputs or {}).items(): s.set(nd, k, v)
        return nd
    def set(s, nd, k, v):
        sock = nd.inputs[k]
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif hasattr(v, 'outputs'): s.t.links.new(v.outputs[0], sock)
        else:
            if sock.type == 'RGBA' and len(v) == 3: v = (*v, 1)
            sock.default_value = v
    def math(s, op, a, b=0.0, c=None, clamp=False):
        nd = s.n('ShaderNodeMath', operation=op, use_clamp=clamp); s.set(nd, 0, a); s.set(nd, 1, b)
        if c is not None: s.set(nd, 2, c)
        return nd.outputs[0]
    def mix(s, f, a, b):
        nd = s.n('ShaderNodeMix', data_type='RGBA'); s.set(nd, 0, f)
        for i, v in ((6, a), (7, b)):
            if isinstance(v, tuple): nd.inputs[i].default_value = (*v, 1) if len(v) == 3 else v
            else: s.t.links.new(v if isinstance(v, bpy.types.NodeSocket) else v.outputs[0], nd.inputs[i])
        return nd.outputs[2]
    def lerp(s, f, a, b):
        nd = s.n('ShaderNodeMapRange'); s.set(nd, 0, f); s.set(nd, 3, a); s.set(nd, 4, b); return nd.outputs[0]
    def done(s, shader): s.t.links.new(shader.outputs[0], s.out.inputs[0]); return s.m


def img(name, colorspace='sRGB'):
    path = os.path.abspath(name if os.path.isabs(name) else os.path.join(TEX, name))
    i = bpy.data.images.load(path, check_existing=True); i.colorspace_settings.name = colorspace; return i


def finish(k, scale=1.6):
    co = k.n('ShaderNodeTexCoord').outputs['Object']
    mp = k.n('ShaderNodeMapping', {'Vector': co}); mp.inputs['Scale'].default_value = (scale, scale * .25, scale)
    s = k.n('ShaderNodeSeparateColor', {0: k.n('ShaderNodeTexImage', {'Vector': mp.outputs[0]}, image=img('finish.png', 'Non-Color')).outputs[0]})
    return s.outputs[0], s.outputs[1], s.outputs[2]


def metal_nodes(k, base=(.052, .056, .066), rough=.36, brushed=True):
    """Dark anodised aluminium: brushed along y, with the wear a real panel has (a little unevenness
    in the finish, fine hairlines), so highlights are never perfectly clean."""
    hair, blot, _ = finish(k, 1.6 if brushed else 2.7)
    r = k.math('ADD', rough, k.math('ADD', k.math('MULTIPLY', k.math('SUBTRACT', hair, .5), .16), k.math('MULTIPLY', k.math('SUBTRACT', blot, .5), .16)))
    tint = k.lerp(hair, .72, 1.28)
    col = k.mix(1.0, (0, 0, 0), base) ; vm = k.n('ShaderNodeVectorMath', operation='SCALE'); k.t.links.new(col, vm.inputs[0]); k.t.links.new(tint, vm.inputs['Scale'])
    bump = k.n('ShaderNodeBump', {'Height': hair, 'Strength': .05, 'Distance': .002})
    return vm.outputs[0], r, bump.outputs[0]


def panel_material(state='line', name='panel', sockets=False):
    """sockets: a plate, dark and empty where the raised keys and knobs sit."""
    k = N(name)
    uv = k.n('ShaderNodeUVMap', uv_map='UVMap').outputs[0]
    emit = k.n('ShaderNodeTexImage', {'Vector': uv}, image=img(f'emit-{state}.png'), interpolation='Cubic', name='emit')
    mat = k.n('ShaderNodeTexImage', {'Vector': uv}, image=img(f'mat-{state}.png', 'Non-Color'), name='mat')
    sep = k.n('ShaderNodeSeparateColor', {0: mat.outputs[0]})
    lit, well = sep.outputs[0], sep.outputs[1]
    base, rough, nrm = metal_nodes(k)
    base = k.mix(well, base, (.004, .004, .005))
    base = k.mix(lit, base, (.02, .02, .02))
    glow = k.n('ShaderNodeValue', name='glow', label='glow'); glow.outputs[0].default_value = 1.0
    light = glow.outputs[0]; tint = k.n('ShaderNodeRGB', name='tint', label='tint'); tint.outputs[0].default_value = (1, 1, 1, 1); lamp = k.n('ShaderNodeVectorMath', {0: emit.outputs[0], 1: tint.outputs[0]}, operation='MULTIPLY').outputs[0]
    dull = k.math('MAXIMUM', lit, well)
    if sockets:
        so = k.n('ShaderNodeTexImage', {'Vector': uv}, image=sockets_image()).outputs[0]
        base = k.mix(so, base, (.003, .003, .004)); light = k.math('MULTIPLY', light, k.math('SUBTRACT', 1.0, so)); dull = k.math('MAXIMUM', dull, so)
    p = k.n('ShaderNodeBsdfPrincipled', {'Base Color': base, 'Metallic': k.lerp(dull, 1.0, 0.0), 'Roughness': k.mix(well, rough, (.32, .32, .32)),
                                         'Anisotropic': .55, 'Anisotropic Rotation': .25, 'Normal': nrm,
                                         'Emission Color': lamp, 'Emission Strength': light})
    return k.done(p)


def sockets_image():
    if 'sockets' in bpy.data.images: return bpy.data.images['sockets']
    w, h = 2240, 1440; a = np.zeros((h, w), np.float32)
    for (x, y, kw, kh), r, g, _ in KEYS.values():
        yy, xx = np.mgrid[0:h, 0:w] / 2.0; dx = np.maximum(np.maximum(x + r - xx, xx - (x + kw - r)), 0); dy = np.maximum(np.maximum(y + r - yy, yy - (y + kh - r)), 0); a = np.maximum(a, np.clip((r + .6 - np.hypot(dx, dy)) * 2, 0, 1))
    i = bpy.data.images.new('sockets', w, h, float_buffer=True); i.colorspace_settings.name = 'Non-Color'
    i.pixels.foreach_set(np.repeat(a[::-1, :, None], 4, 2).astype(np.float32).ravel()); i.pack(); return i


def side_material(name='edge', base=(.10, .105, .12), rough=.22):
    k = N(name); b, r, nrm = metal_nodes(k, base, rough, brushed=False)
    return k.done(k.n('ShaderNodeBsdfPrincipled', {'Base Color': b, 'Metallic': 1.0, 'Roughness': r}))


def emission(name, color, strength):
    k = N(name)
    e = k.n('ShaderNodeEmission', {'Color': color, 'Strength': strength}, name='emission')
    return k.done(e)


def led_material(name, color):
    """An LED behind a small smoked lens: `power` 0 = off, 1 = lit."""
    k = N(name); pw = k.n('ShaderNodeValue', name='power', label='power'); pw.outputs[0].default_value = 1.0
    p = k.n('ShaderNodeBsdfPrincipled', {'Base Color': (.022, .024, .03), 'Roughness': .7, 'Specular IOR Level': .12,   # matte: an unlit one must not catch a lamp and look lit
                                         'Emission Color': color,
                                         'Emission Strength': k.math('MULTIPLY', pw.outputs[0], 5.0)})
    return k.done(p)


def picture_material(name, image, strength=2.2, uv='UVMap', gain=None):
    """A lit screen: the picture's own colours, over black glass."""
    k = N(name)
    t = k.n('ShaderNodeTexImage', {'Vector': k.n('ShaderNodeUVMap', uv_map=uv).outputs[0]}, image=image, interpolation='Cubic', extension='CLIP', name='picture')
    st = k.n('ShaderNodeValue', name='power', label='power'); st.outputs[0].default_value = strength
    p = k.n('ShaderNodeBsdfPrincipled', {'Base Color': (.004, .004, .006), 'Roughness': .28, 'Emission Color': t.outputs[0], 'Emission Strength': st.outputs[0]})
    return k.done(p)


def glass_material(tint=(1, 1, 1), rough=.015, amount=1.0):
    """The pane over the screen: clear from the front, reflecting more the flatter you look at it.
    No refraction (the pane is thin), which also keeps it free of noise."""
    k = N('pane')
    fr = k.n('ShaderNodeFresnel', {'IOR': 1.5}).outputs[0]
    smudge = finish(k, .16)[2]
    g = k.n('ShaderNodeBsdfGlossy', {'Color': (1, 1, 1), 'Roughness': k.lerp(smudge, rough, rough + .05)})
    tr = k.n('ShaderNodeBsdfTransparent', {'Color': tint})
    m = k.n('ShaderNodeMixShader'); k.set(m, 0, k.math('MULTIPLY', fr, amount)); k.t.links.new(tr.outputs[0], m.inputs[1]); k.t.links.new(g.outputs[0], m.inputs[2])
    return k.done(m)


class Knob:
    """Skin.cpp's knob, turned from metal: LED ring, knurled skirt, dished cap, lit pointer."""
    def __init__(s, name, cx, cy, coll, parent, mats, size=44.0):
        s.size = size; s.root = link(bpy.data.objects.new(name, None), coll); s.root.location = (X(cx), Y(cy), 0); s.root.parent = parent
        r = size * .325 / 100
        prof = [(r * 1.16, -.01), (r * 1.16, .012), (r * 1.12, .02), (r * 1.03, .02), (r * 1.03, .028), (r * 1.0, .034), (r * .985, .115), (r * .955, .138), (r * .925, .147),
                (r * .90, .149), (r * .87, .146), (r * .84, .139), (r * .6, .128), (r * .3, .122), (0, .120)]
        s.cap = lathe(name + '-cap', prof, [mats['skirt'], mats['spun'], mats['edge']], lambda k: 2 if k < 4 or 6 <= k <= 10 else (0 if k < 6 else 1), steps=360, coll=coll, knurl=(5, 6, 60, .0035))
        s.cap.parent = s.root
        out, inn, wd = .65 * size * .36 / 100, .65 * size * .12 / 100, (size * .02 + 1.6) / 100
        bm_r = ((-wd / 2) * 100 + W / 2, H / 2 - out * 100, wd * 100, (out - inn) * 100)
        s.pointer = slab(name + '-pointer', bm_r, .118, .1385, [mats['pointer']] * 2, radii_px=(wd * 50,) * 4, bevel=.004, coll=coll); s.pointer.parent = s.cap
        s.leds = []
        span = (KNOB_END - KNOB_START) / LEDS; ln = span * .58
        for i in range(LEDS):
            a = KNOB_START + span * i + (span - ln) / 2
            m = led_material(f'{name}-led{i}', heat(i / (LEDS - 1)))
            o = arc_bar(f'{name}-led{i}', size * .47 / 100, size * .045 / 100, a, a + ln, -.004, .012, m, coll); o.parent = s.root
            s.leds.append(m)

    def set(s, prop, frame=None):
        s.cap.rotation_euler.z = -(KNOB_START + max(0, min(1, prop)) * (KNOB_END - KNOB_START))
        if frame is not None: s.cap.keyframe_insert('rotation_euler', index=2, frame=frame)
        for i, m in enumerate(s.leds):
            t = i / (LEDS - 1); v = m.node_tree.nodes['power'].outputs[0]
            edge = 1.0 if t <= prop + 1e-6 and prop > 0 else 0.0
            v.default_value = edge
            if frame is not None: v.keyframe_insert('default_value', frame=frame)


KEYS = {  # raised keys: rect (points), corner radius, the group they belong to, how proud they stand
    'canvas-key': ((478, 14, 92, 24), 5, 'header', .045), 'select-key': ((18.5, 62.5, 35.5, 23.5), 5, 'toolbar', .045),
    'add-text': ((785, 61, 94, 26), 5, 'toolbar', .06), 'add-image': ((889, 61, 102, 26), 5, 'toolbar', .06), 'clear': ((1026, 61, 77, 26), 5, 'toolbar', .06),
    'cap-size': ((207.5, 65, 11, 18), 2.5, 'toolbar', .07), 'cap-soft': ((391.5, 65, 11, 18), 2.5, 'toolbar', .07), 'cap-strength': ((617.5, 65, 11, 18), 2.5, 'toolbar', .07),
    'i-text': ((858, 149, 117, 26), 5, 'inspector', .06), 'i-image': ((986, 149, 117, 26), 5, 'inspector', .06), 'smooth': ((938, 566, 84, 24), 5, 'inspector', .045),
    'length': ((309, 649, 94, 26), 5, 'footer', .06), 'transport': ((421.5, 650, 81, 24), 5, 'footer', .045), 'repeat': ((551, 649, 76, 26), 5, 'footer', .06),
    'host': ((645.5, 650, 45, 24), 5, 'footer', .045), 'preview': ((871.5, 641.5, 41, 41), 20.5, 'footer', .075), 'bounce': ((933, 649, 170, 26), 5, 'footer', .06)}
KEYS.update({f'k{i}': ((857.5, y - 11, w, 22), 4, 'inspector', .035) for i, (y, w) in enumerate(zip((344, 370, 396, 422, 448, 474, 500, 526), (47, 47, 66, 77, 26, 55, 29, 78)))})
HOLE = (9, 112, 810, 485)          # the bezel's opening
PLOT = (48.0, 118.0, 764.0, 462.0) # the canvas's plot (take json: canvas-plot)


class Window:
    def __init__(s, coll=None, screen='screen-line.png'):
        s.coll = coll or bpy.data.collections.new('window')
        if coll is None: bpy.context.scene.collection.children.link(s.coll)
        s.root = link(bpy.data.objects.new('window', None), s.coll)
        s.panel = panel_material(); s.plate = panel_material(name='plate', sockets=True); s.edge = side_material(); m = [s.plate, s.edge]; mk = [s.panel, s.edge]
        s.groups = {}
        for g in ('back', 'screen', 'picture', 'pane', 'frame', 'header', 'toolbar', 'inspector', 'footer'):
            e = link(bpy.data.objects.new('g-' + g, None), s.coll); e.parent = s.root; s.groups[g] = e
        c = s.coll; T = .16
        def add(ob, g): ob.parent = s.groups[g]; return ob
        s.back = add(slab('back', (0, 0, 1120, 720), -.30, -T - .004, [side_material('back', (.018, .019, .024), .50)] * 2, (12,) * 4, .02, coll=c), 'back')
        s.header = add(slab('header', (0, 0, 1120, 51.6), -T, 0, m, (12, 12, .5, .5), .008, coll=c), 'header')
        s.toolbar = add(slab('toolbar', (0, 52.0, 1120, 43.6), -T, 0, m, (.5,) * 4, .008, coll=c), 'toolbar')
        s.frame = add(slab('frame', (0, 96, 840.6, 511.6), -T, 0, m, (.5,) * 4, .008, hole_px=HOLE, hole_r=9, coll=c), 'frame')
        s.inspector = add(slab('inspector', (841, 96, 279, 511.6), -T, 0, m, (.5,) * 4, .008, coll=c), 'inspector')
        s.footer = add(slab('footer', (0, 608, 1120, 112), -T, 0, m, (.5, .5, 12, 12), .008, coll=c), 'footer')
        s.keys = {}
        for name, (r, rad, g, hgt) in KEYS.items():
            s.keys[name] = add(slab('key-' + name, r, -.02, hgt, mk, (rad,) * 4, min(.012, hgt * .3), coll=c), g)
        s.screen_mat = picture_material('screen', img(screen) if screen else None)
        s.screen = add(plane('screen', (4, 108, 824, 496), -.085, s.screen_mat, c, own_uv=True), 'screen')
        s.pane_mat = glass_material()
        s.pane = add(plane('pane', (8, 111, 812, 487), -.012, s.pane_mat, c, (9,) * 4), 'pane')
        s.rims = []                                                              # the sheets' polished edges, lit only when the window is apart
        for n, col, r, z in (('pane', (.62, .74, 1.0), 7, -.015), ('picture', (1.0, .13, .30), 9, -.080), ('screen', (1.0, .33, .07), 5, -.095)):
            m_ = emission(n + '-edge', col, 0.0); s.rims.append((add(slab(n + '-edge', (r, 103 + r, 828 - 2 * r, 503 - 2 * r), z - .011, z + .011, [m_] * 2, (9.5,) * 4, .003, hole_px=(r + 2, 105 + r, 824 - 2 * r, 499 - 2 * r), hole_r=8.5, coll=c), n), m_))
        mats = {'edge': s.edge, 'pointer': emission('pointer', lin('fff6dc'), 7.0), 'skirt': side_material('skirt', (.05, .053, .062), .34), 'spun': s.spun()}
        s.knobs = {n: Knob('knob-' + n, x, 661.5, c, s.groups['footer'], mats) for n, x in (('density', 62), ('contrast', 142), ('level', 222))}
        s.knobs['density'].set(.8168); s.knobs['contrast'].set(.4667); s.knobs['level'].set(.82)
        s.dens_mat = picture_material('density-value', img('density/040.png'), 1.6); s.dens_mat.blend_method = 'BLEND' if hasattr(s.dens_mat, 'blend_method') else s.dens_mat.blend_method
        s.dens = add(plane('density-value', (24, 688, 76, 18), .0006, s.dens_mat, c, own_uv=True), 'footer')
        s.decal(s.dens_mat)

    def state(s, name):
        """The window as the plug-in had it: 'line' (hand.png hidden), 'brush' (the Brush tool on), 'final'."""
        if getattr(s, 'now', None) == name: return
        s.now = name
        for m in (s.panel, s.plate): n = m.node_tree.nodes; n['emit'].image = img(f'emit-{name}.png'); n['mat'].image = img(f'mat-{name}.png', 'Non-Color')
        s.picture(f'screen-{name}.png')

    def picture(s, file):
        """What is on the canvas."""
        n = s.screen_mat.node_tree.nodes['picture']; old = n.image; n.image = img(file)
        if old and old != n.image and not os.path.basename(old.filepath).startswith('screen-') and old.users == 0: bpy.data.images.remove(old)

    @staticmethod
    def decal(mat):
        """Shows only the lit pixels of a picture (the panel stays the panel)."""
        t = mat.node_tree; e = t.nodes.new('ShaderNodeEmission'); tr = t.nodes.new('ShaderNodeBsdfTransparent'); ad = t.nodes.new('ShaderNodeAddShader')
        t.links.new(t.nodes['picture'].outputs[0], e.inputs[0]); t.links.new(t.nodes['power'].outputs[0], e.inputs[1])
        t.links.new(e.outputs[0], ad.inputs[0]); t.links.new(tr.outputs[0], ad.inputs[1])
        t.links.new(ad.outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])

    @staticmethod
    def spun():
        k = N('spun')     # a lathe-turned cap: highlights run as spokes from the middle
        co = k.n('ShaderNodeTexCoord').outputs['Object']
        rad = k.n('ShaderNodeVectorMath', {0: co}, operation='LENGTH').outputs['Value']
        rings = k.n('ShaderNodeTexNoise', {'Scale': 900.0, 'Detail': 3.0}, noise_dimensions='1D'); k.t.links.new(rad, rings.inputs['W'])
        tan = k.n('ShaderNodeTangent', direction_type='RADIAL', axis='Z')
        b = k.n('ShaderNodeBump', {'Height': rings.outputs[0], 'Strength': .06, 'Distance': .001})
        return k.done(k.n('ShaderNodeBsdfPrincipled', {'Base Color': (.085, .09, .105), 'Metallic': 1.0, 'Roughness': k.lerp(rings.outputs[0], .24, .40),
                                                       'Anisotropic': .8, 'Tangent': tan.outputs[0], 'Normal': b.outputs[0]}))
