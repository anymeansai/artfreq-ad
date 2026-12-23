"""Depth pictures of a posed hand on the canvas's own shape, 1528 x 924."""
import os, sys
import numpy as np, bpy, cv2
sys.path.insert(0, os.path.dirname(__file__))

W, H = 1528, 924


class DepthCam:
    """An orthographic look along -z at a mesh; heights come back in the mesh's own units."""
    def __init__(s, hand):
        bpy.ops.wm.read_factory_settings(use_empty=True); s.sc = sc = bpy.context.scene; s.h = hand
        sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1; sc.cycles.use_denoising = False
        sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100; sc.render.use_persistent_data = True
        s.me = bpy.data.meshes.new('h'); s.me.from_pydata(hand.V.tolist(), [], hand.F); s.o = bpy.data.objects.new('h', s.me); sc.collection.objects.link(s.o)
        m = s.o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = 3
        # height as light: emission = z
        k = bpy.data.materials.new('z'); k.use_nodes = True; t = k.node_tree; t.nodes.clear()
        g, x, e, o = (t.nodes.new(n) for n in ('ShaderNodeNewGeometry', 'ShaderNodeSeparateXYZ', 'ShaderNodeEmission', 'ShaderNodeOutputMaterial'))
        a = t.nodes.new('ShaderNodeMath'); a.operation = 'ADD'; a.inputs[1].default_value = 2
        t.links.new(g.outputs['Position'], x.inputs[0]); t.links.new(x.outputs[2], a.inputs[0]); t.links.new(a.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], o.inputs[0]); s.me.materials.append(k)
        c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; s.co = bpy.data.objects.new('c', c); sc.collection.objects.link(s.co); s.co.location = (0, 0, 5); sc.camera = s.co
        w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
        for n in w.node_tree.nodes:
            if n.type == 'BACKGROUND': n.inputs[1].default_value = 0
        r = sc.render.image_settings; r.media_type = 'IMAGE'; r.file_format = 'OPEN_EXR'; r.color_depth = '32'; r.exr_codec = 'ZIP'

    def shoot(s, P, cx, cy, height):
        tmp = f'/dev/shm/z{os.getpid()}.exr'
        s.me.vertices.foreach_set('co', P.astype(np.float32).ravel()); s.me.update()
        s.co.location.x, s.co.location.y = cx, cy; s.co.data.ortho_scale = height * W / H; s.sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        import OpenImageIO as oiio
        a = oiio.ImageBuf(tmp).get_pixels(oiio.FLOAT)[..., 0]
        return np.where(a > .01, a - 2, np.nan)


def picture(z, lo, hi, floor=.30, gamma=1.0):
    v = np.clip((z - lo) / (hi - lo), 0, 1) ** gamma * (1 - floor) + floor
    return np.where(np.isnan(z), 0, v)
