"""The spectrogram standing up: one glowing line per ArtFreq sine, as high as that sine is loud, on
the canvas's own plot, over a black glossy skin that hides what is behind (so a picture has a body)."""
import bpy, numpy as np
from geo import X, Y, link
from ui3d import N, lin, PLOT

SPECTRUM = ['07080c', '1b1036', '3d1466', '7a1f7f', 'b83a6e', 'e8664a', 'f9a13a', 'fce7a0', 'ffffff']   # the canvas's colours, quiet to loud
STOPS = np.array([lin(c) for c in SPECTRUM], np.float32)


def spectrum(v):
    v = np.clip(v, 0, 1) * (len(STOPS) - 1); i = np.minimum(v.astype(int), len(STOPS) - 2); f = (v - i)[..., None]
    return STOPS[i] * (1 - f) + STOPS[i + 1] * f


class Ridges:
    def __init__(s, lines, cols, parent, coll=None, z=-.078, radius=.0075, skin=True, rect=PLOT):
        s.n, s.m, s.z, s.r = lines, cols, z, radius
        x, y, w, h = rect; s.x = np.array([X(x + w * (i + .5) / cols) for i in range(cols)], np.float32); s.y = np.array([Y(y + h * (1 - (j + .5) / lines)) for j in range(lines)], np.float32)
        cu = bpy.data.hair_curves.new('ridges'); cu.add_curves([cols] * lines); s.cu = cu
        for a, t in (('radius', 'FLOAT'), ('glow', 'FLOAT_VECTOR'), ('velocity', 'FLOAT_VECTOR')):
            if a not in cu.attributes: cu.attributes.new(a, t, 'POINT')
        s.ob = link(bpy.data.objects.new('ridges', cu), coll); s.ob.parent = parent
        # a tube of light: hot in the middle, deeper in colour towards its edges
        k = N('ridge'); g = k.n('ShaderNodeAttribute', attribute_name='glow'); pw = k.n('ShaderNodeValue', name='power'); pw.outputs[0].default_value = 1
        core = k.math('POWER', k.math('SUBTRACT', 1.0, k.n('ShaderNodeLayerWeight', {'Blend': .5}).outputs['Facing']), 1.4)
        col = k.n('ShaderNodeVectorMath', operation='MULTIPLY'); k.t.links.new(g.outputs['Color'], col.inputs[0]); k.t.links.new(k.mix(core, (.62, .19, .17), (1.28, 1.08, .86)), col.inputs[1])
        k.done(k.n('ShaderNodeEmission', {'Color': col.outputs[0], 'Strength': pw.outputs[0]})); s.mat = k.m; s.mat.cycles.emission_sampling = 'NONE'; cu.materials.append(s.mat)
        s.skin = None
        if skin:
            c2 = cols // 2; s.c2 = c2; F = (np.arange((lines - 1) * (c2 - 1)).reshape(lines - 1, c2 - 1) + np.arange(lines - 1)[:, None])
            q = np.stack([F, F + 1, F + c2 + 1, F + c2], -1).reshape(-1, 4); me = bpy.data.meshes.new('skin'); me.vertices.add(lines * c2); me.loops.add(q.size); me.polygons.add(len(q))
            me.loops.foreach_set('vertex_index', q.ravel().astype(np.int32)); me.polygons.foreach_set('loop_start', np.arange(len(q), dtype=np.int32) * 4); me.polygons.foreach_set('use_smooth', np.ones(len(q), bool)); me.update(calc_edges=True)
            k = N('skin'); s.skin_mat = k.done(k.n('ShaderNodeBsdfPrincipled', {'Base Color': (.006, .005, .008), 'Roughness': .22, 'IOR': 1.5})); me.materials.append(s.skin_mat)
            s.skin = link(bpy.data.objects.new('skin', me), coll); s.skin.parent = parent

    def set(s, h, amp=1.6, power=1.7, rest=.0, light=(-.45, .35, .82), shade=.75, glow=None, vel=None, taper=None, thick=None, color_of=None, bare=None):
        """h (lines, cols) 0..1. rest = brightness of a silent line. light = where the form is lit from.
        glow (lines, cols) multiplies the light. taper hides silent parts (radius 0)."""
        z = s.z + h * amp; P = np.empty((s.n, s.m, 3), np.float32); P[..., 0] = s.x; P[..., 1] = s.y[:, None]; P[..., 2] = z + s.r
        dx, dy = s.x[1] - s.x[0], s.y[1] - s.y[0]; gy, gx = np.gradient(z); L = np.array(light, np.float32); L = L / np.linalg.norm(L)
        gx = gx / dx; gy = gy / dy; nl = (-gx * L[0] - gy * L[1] + L[2]) / np.sqrt(1 + gx * gx + gy * gy)
        v = np.clip(h if color_of is None else color_of, 0, 1); f = (1 - shade) + shade * np.clip(nl, 0, 1) ** 1.2 * 1.25
        c = np.clip((v - .10) / .80, 0, 1) if color_of is None else v            # more colour between the back of the hand and its edges
        col = spectrum(np.clip(c * .93, 0, 1) * (1 - .22 * shade + .22 * shade * np.clip(nl, 0, 1))) * (power * (.22 + 1.2 * c ** 1.3) * f)[..., None]
        if rest: col = np.maximum(col, STOPS[3] * rest)
        if glow is not None: col = col * glow[..., None]
        r = np.full((s.n, s.m), s.r, np.float32) if thick is None else (s.r * thick).astype(np.float32)
        if taper is not None: r = r * np.clip(h / taper, 0, 1)
        s.cu.attributes['position'].data.foreach_set('vector', P.ravel()); s.cu.attributes['radius'].data.foreach_set('value', r.ravel()); s.cu.attributes['glow'].data.foreach_set('vector', col.astype(np.float32).ravel())
        V = np.zeros_like(P); V[..., 2] = 0 if vel is None else vel * amp
        s.cu.attributes['velocity'].data.foreach_set('vector', V.ravel()); s.cu.update_tag()
        if s.skin:
            q = P[:, ::2][:, :s.c2].copy()
            if bare is not None: q[bare[0], :bare[1] // 2, 2] = s.z + s.r          # this line hangs free, nothing under it
            q[..., 2] = np.minimum(q[..., 2], np.minimum(np.roll(q[..., 2], 1, 1), np.roll(q[..., 2], -1, 1))) - 2.2 * s.r - .012 * (q[..., 2] < s.z + 3 * s.r)   # flush under the screen where nothing sounds
            s.skin.data.vertices.foreach_set('co', q.ravel()); s.skin.data.update()
