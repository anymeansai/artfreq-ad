"""The 3D ArtFreq window without anything lit on it, and a map of which point of the window every pixel shows.
The film puts the plug-in's real pictures there (film.py), so a shot whose camera stands still needs one render, not one a frame.

    python3 plate.py <out dir> <page> <mat.png> <density> <contrast> <level> <spp> <frames>      page: text | layers | image; the three knobs 0 to 1"""
import json, math, os, sys, bpy, numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/../../hero/scene', HERE]
import rig
from cam import CAM
out, page, mat = sys.argv[1:4]; knobs = dict(zip(('density', 'contrast', 'level'), map(float, sys.argv[4:7]))); spp = int(sys.argv[7]); scale = float(os.environ.get('SCALE', 1)); frames = []
for p in sys.argv[8].split(','): a, _, b = p.partition('-'); b, _, st = b.partition(':'); frames += range(int(a), int(b or a) + 1, int(st or 1))
bpy.ops.wm.open_mainfile(filepath=HERE + '/../../hero/saved/models/artfreq-window.blend'); sc = bpy.context.scene; D = bpy.data
w = D.worlds.new('dark'); w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); b.inputs[0].default_value = (.055, .055, .06, 1); b.inputs[1].default_value = .10; sc.world = w
for o in list(D.objects):
    if o.type == 'LIGHT': o.visible_camera = False
    if o.name == 'fill': o.data.color = (1, .62, .40); o.data.energy *= .5
    if o.name == 'density-value' or (page != 'layers' and o.name.startswith(('key-i-', 'key-k', 'key-smooth'))) : o.hide_render = True

def lamp(name, loc, to, size, power, color=(1, 1, 1)): o = rig.strip(name, loc, to, size, power, color); return o
lamp('front', (-3.5, 10.5, 13), (-1, 1.2, 0), (13, 2.2), 1500, (.90, .94, 1)); lamp('low', (4, -9.5, 7), (1, -2.6, 0), (9, 1.2), 420, (1, .80, .62))
dark = D.collections.new('no lamp in the glass'); [dark.objects.link(D.objects[n]) for n in ('pane', 'screen')]
for l in D.objects:
    if l.type == 'LIGHT' and l.name in ('front', 'low'):
        l.light_linking.receiver_collection = dark
        for o in dark.collection_objects: o.light_linking.link_state = 'EXCLUDE'
#    # two long softboxes that the brushed metal shows when it is seen straight on
if page != 'layers':                                          # other pages of the inspector have other buttons than the model's: the real picture lies on the bare plate there
    i = D.images['sockets']; W, H = i.size; a = np.empty(W * H * 4, np.float32); i.pixels.foreach_get(a); a = a.reshape(H, W, 4); a[int(H * (1 - 600 / 720)):int(H * (1 - 100 / 720)), int(W * 845 / 1120):] = 0; i.pixels.foreach_set(a.ravel()); i.update()

for n, v in knobs.items():
    c = D.objects[f'knob-{n}-cap']; c.animation_data_clear(); c.rotation_euler.z = -(math.pi * 1.25 + v * math.pi * 1.5)
    for i in range(13): m = D.materials[f'knob-{n}-led{i}'].node_tree; m.animation_data_clear(); m.nodes['power'].outputs[0].default_value = float(i / 12 <= v + 1e-6)
m = D.images.load(mat); m.colorspace_settings.name = 'Non-Color'
for k in ('panel', 'plate'): n = D.materials[k].node_tree; n.animation_data_clear(); n.nodes['mat'].image = m; n.nodes['glow'].outputs[0].default_value = 0
n = D.materials['screen'].node_tree; n.animation_data_clear(); n.nodes['power'].outputs[0].default_value = 0
r = sc.render; r.resolution_x, r.resolution_y = 1080, 1920; r.engine = 'CYCLES'; r.use_persistent_data = True; r.threads_mode = 'FIXED'; r.threads = int(os.environ.get('THREADS', 4)); r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_mode = 'RGB'
c = sc.camera; c.animation_data_clear(); c.data.animation_data_clear(); c.rotation_mode = 'QUATERNION'; c.data.dof.focus_object = None; c.data.dof.use_dof = False; c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 36

def look(f):
    pos, to, lens, roll = CAM(f); c.location = pos; rig.aim(c, to, roll); c.data.lens = lens; bpy.context.view_layer.update()

# the second pass: every material says where on the window it is: u, v, and 100 = plate, 200 = screen, 300 = anything else, less how much of it is an empty socket
swap = []
for m in D.materials:
    if not m.node_tree or not m.users: continue
    t = m.node_tree; o = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
    if not o or not o.inputs[0].links: continue
    kind = {'panel': 100, 'plate': 100, 'screen': 200}.get(m.name, 300); e = t.nodes.new('ShaderNodeEmission'); u = t.nodes.new('ShaderNodeUVMap'); u.uv_map = 'UVMap'; s = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(u.outputs[0], s.inputs[0])
    k = t.nodes.new('ShaderNodeCombineXYZ'); t.links.new(s.outputs[0], k.inputs[0]); t.links.new(s.outputs[1], k.inputs[1]); k.inputs[2].default_value = kind; t.links.new(k.outputs[0], e.inputs[0])
    if m.name == 'plate':
        so = next(n for n in t.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name == 'sockets'); q = t.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; t.links.new(so.outputs[0], q.inputs[0]); q.inputs[1].default_value = -50; q.inputs[2].default_value = 100; t.links.new(q.outputs[0], k.inputs[2])
    swap.append((t, o, o.inputs[0].links[0].from_socket, e.outputs[0]))

def passes(uv):
    for t, o, a, e in swap: t.links.new(e if uv else a, o.inputs[0])
    y = sc.cycles; y.samples = 1 if uv else spp; y.adaptive_min_samples = 0 if uv else min(9, spp); y.use_denoising = not uv; y.use_adaptive_sampling = not uv; y.pixel_filter_type = 'BOX' if uv else 'BLACKMAN_HARRIS'; y.filter_width = .01 if uv else 1.5
    r.resolution_percentage = round(scale * (200 if uv else 100)); r.image_settings.color_depth = '32' if uv else '16'; r.image_settings.exr_codec = 'ZIP'; w.node_tree.nodes['Background'].inputs[1].default_value = 0 if uv else .10
    for n in ('pane', 'pane-edge', 'screen-edge', 'picture-edge'): D.objects[n].hide_render = uv or n != 'pane'
    r.use_motion_blur = False

os.makedirs(out, exist_ok=True)
for uv in (False, True):
    passes(uv)
    for f in frames:
        p = f'{out}/{f:04d}-{"uv" if uv else "base"}.exr'
        if os.path.exists(p): continue
        look(f); r.filepath = p[:-4] + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(p[:-4] + '.part.exr', p)
        d = c.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=1080, y=1920) @ c.matrix_world.inverted(); json.dump([list(v) for v in d], open(f'{out}/{f:04d}.json', 'w')); print('PLATE', p, flush=True)
