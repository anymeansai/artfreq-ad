"""ArtFreq FX's window as an object, like ui3d.Window for ArtFreq: every plate and key where the plug-in's own
window (720 x 440, version 1.1.2) has it, carrying that window's own pixels. It has two layouts: Carve, and
Carve + Draw, where a strip of sound settings slides in and the canvas makes room."""
import bpy
from geo import X, Y, slab, plane, link
from ui3d import N, img, panel_material, side_material, glass_material, picture_material

OX, OY = 200, 140                                                    # its corner on the 1120 x 720 sheet
def at(x, y, w, h): return (x + OX, y + OY, w, h)
PLOT = at(46, 62, 652, 300)                                          # the canvas's plot in Carve
K, KX, KY = .892, .0132, -.1494                                      # and in Carve + Draw: this much smaller, moved by this
KEYS = {'live': ((589, 10, 51, 24), 12, 'header', .045), 'add-text': ((112, 406, 61, 28), 5, 'footer', .06), 'add-image': ((177, 406, 68, 28), 5, 'footer', .06), 'layers': ((249, 406, 75, 28), 5, 'footer', .06),
        'length': ((540, 406, 82, 28), 5, 'footer', .06), 'repeat': ((628, 406, 76, 28), 5, 'footer', .06), 'select': ((13, 409, 29, 22), 5, 'footer', .045)}
MODES = {'carve': ((157, 10, 47, 24), 5, 'header', .06), 'draw': ((204.5, 10, 92.5, 24), 5, 'header', .06)}
CANVAS = {'a': dict(bezel=(3, 53, 706, 330), hole=(7.2, 57.2, 697.8, 320.8), screen=(6, 56, 700, 324), pane=(6.5, 56.5, 699, 322.5)),
          'b': dict(bezel=(38, 85, 636, 298), hole=(42.2, 89.2, 627.8, 288.8), screen=(40, 88, 632, 292), pane=(41, 88, 630, 291))}


def fade_nodes(mat, second):
    """The canvas goes from its picture to a second one: all of it (`fade`) or left of an edge (`edge`, `soft`); `keep` darkens what is right (or left) of it."""
    t = mat.node_tree; n, l = t.nodes, t.links; a = n['picture']; p = next(x for x in n if x.type == 'BSDF_PRINCIPLED'); b = n.new('ShaderNodeTexImage'); b.name = 'second'; b.interpolation = 'Cubic'; b.extension = 'CLIP'; b.image = img(second); uv = a.inputs[0].links[0].from_socket; l.new(uv, b.inputs[0])
    v = {}
    for k, d in (('fade', 0.), ('edge', -1.), ('soft', 80.)): v[k] = n.new('ShaderNodeValue'); v[k].name = k; v[k].outputs[0].default_value = d
    def f(op, x, y, clampit=False):
        m = n.new('ShaderNodeMath'); m.operation = op; m.use_clamp = clampit
        for i, q in enumerate((x, y)):
            if isinstance(q, (int, float)): m.inputs[i].default_value = q
            else: l.new(q, m.inputs[i])
        return m.outputs[0]
    sx = n.new('ShaderNodeSeparateXYZ'); l.new(uv, sx.inputs[0]); w = f('MAXIMUM', v['fade'].outputs[0], f('MULTIPLY', f('SUBTRACT', v['edge'].outputs[0], sx.outputs[0]), v['soft'].outputs[0], True))
    m = n.new('ShaderNodeMix'); m.data_type = 'RGBA'; ra = [x for x in m.inputs if x.type == 'RGBA']; l.new(w, m.inputs[0]); l.new(a.outputs[0], ra[0]); l.new(b.outputs[0], ra[1]); l.new(next(x for x in m.outputs if x.type == 'RGBA'), p.inputs['Emission Color'])
    return {k: q.outputs[0] for k, q in v.items()} | {'second': b, 'power': n['power'].outputs[0], 'first': a}


class FXWindow:
    def __init__(s, coll=None, scale=1.35):
        s.coll = coll or bpy.data.collections.new('fx-window')
        if coll is None: bpy.context.scene.collection.children.link(s.coll)
        c = s.coll; s.root = link(bpy.data.objects.new('fx-window', None), c); s.root.scale = (scale,) * 3; s.scale = scale; s.groups = {}
        for g in ('back', 'body', 'canvas-a', 'canvas-b', 'relief', 'header', 'strip', 'footer'): e = link(bpy.data.objects.new('fx-' + g, None), c); e.parent = s.root; s.groups[g] = e
        s.a, s.b = panel_material('fx-carve', 'fx-panel-a'), panel_material('fx-draw', 'fx-panel-b'); s.edge = side_material('fx-edge'); T = .16
        def add(o, g): o.parent = s.groups[g]; return o
        s.back = add(slab('fx-back', at(0, 0, 720, 440), -.30, -T - .004, [side_material('fx-back', (.018, .019, .024), .50)] * 2, (12,) * 4, .02, coll=c), 'back')
        def two(name, rect, z0, z1, radii, g, bevel=.008): return [add(slab(f'fx-{name}-{k}', at(*rect), z0, z1, [m, s.edge], radii, bevel, coll=c), g) for k, m in (('a', s.a), ('b', s.b))]
        s.header, s.body, s.footer = two('header', (0, 0, 720, 43.6), -T, 0, (12, 12, .5, .5), 'header'), two('body', (0, 44, 720, 355.6), -T, -.10, (.5,) * 4, 'body'), two('footer', (0, 400, 720, 40), -T, 0, (.5, .5, 12, 12), 'footer')
        s.strip = add(slab('fx-strip', at(0, 44, 720, 32), -.10, .0, [s.b, s.edge], (.5,) * 4, .008, coll=c), 'strip')
        s.keys = {n: two('key-' + n, r, -.02, h, (rad,) * 4, g, min(.012, h * .3)) for n, (r, rad, g, h) in KEYS.items()}
        s.modes = {n: add(slab('fx-mode-' + n, at(*r), -.02, h, [s.a if n == 'carve' else s.b, s.edge], (rad,) * 4, .012, coll=c), g) for n, (r, rad, g, h) in MODES.items()}
        s.screen, s.pane, s.bezel, s.nodes = {}, {}, {}, {}
        for k, m, first, second in (('a', s.a, 'screen-fx-grid.png', 'screen-fx-song.png'), ('b', s.b, 'screen-fx-grid.png', 'screen-fx-draw.png')):
            q = CANVAS[k]; g = 'canvas-' + k; mat = picture_material('fx-screen-' + k, img(first)); s.nodes[k] = fade_nodes(mat, second)
            s.bezel[k] = add(slab('fx-bezel-' + k, at(*q['bezel']), -.12, -.02, [m, s.edge], (12,) * 4, .008, hole_px=at(*q['hole']), hole_r=10, coll=c), g)
            s.screen[k] = add(plane('fx-screen-' + k, at(*q['screen']), -.085, mat, c, own_uv=True), g); s.pane[k] = add(plane('fx-pane-' + k, at(*q['pane']), -.030, glass_material(), c, (10,) * 4), g)
        s.nodes['b']['fade'].default_value = 1; s.layout(0.)

    def layout(s, q):
        """q = 0: Carve. 1: Carve + Draw. In between the canvas shrinks and the strip slides out from under the header."""
        k = 1 + (K - 1) * q; f = (1 - k) / (1 - K); lo = (KX * f, KY * f, -.078 * (1 - k)); b = q >= .5; s.q = q
        s.groups['relief'].scale = (k,) * 3; s.groups['relief'].location = lo; s.groups['canvas-a'].scale = (k,) * 3; s.groups['canvas-a'].location = (lo[0], lo[1], 0)
        j = k / K; s.groups['canvas-b'].scale = (j,) * 3; s.groups['canvas-b'].location = (lo[0] - j * KX, lo[1] - j * KY, 0); s.groups['strip'].location = (0, .32 * (1 - q), -.07 * (1 - q))
        s.show(b)

    def show(s, b, on=True):
        for k, v in (('a', not b), ('b', b)):
            for d in (s.screen, s.pane, s.bezel): d[k].hide_render = not (v and on)
        for pair in (s.header, s.body, s.footer, *s.keys.values()): pair[0].hide_render, pair[1].hide_render = b, not b
        s.modes['carve'].hide_render = b; s.modes['draw'].hide_render = not b; s.strip.hide_render = s.q <= .01
