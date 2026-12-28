"""The 3D windows of ArtFreq and ArtFreq FX with nothing lit on them, and maps of which point of the window every pixel shows.
film3d.py lays the plug-in's real pictures there.   python3 plate.py <out dir> <shot of cam.py> <base|map> <samples> [pictures 0,6,12-20] [mat.png density contrast level: ArtFreq's lit parts and knobs]"""
import json, math, os, sys, bpy, numpy as np
from mathutils import Matrix, Quaternion, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/../../hero/scene']
import rig, cam
out, name, what, spp = sys.argv[1:4] + [int(sys.argv[4])]; S = cam.SHOTS[name]; win = S['win']; WW, HH = cam.SIZE[win]; scale = float(os.environ.get('SCALE', 1)); D = bpy.data; frames = []
for p in (sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] != 'all' else f'0-{S["n"] - 1}').split(','): a, _, b = p.partition('-'); frames += range(int(a), int(b or a) + 1)
if what == 'base' and (len(sys.argv) <= 5 or sys.argv[5] == 'all'): frames = cam.keys(name)
bpy.ops.wm.open_mainfile(filepath=f'{HERE}/../../hero/saved/models/' + ('artfreq-window.blend' if win == 'af' else 'artfreq-fx-window.blend')); sc = bpy.context.scene
still = lambda o: o.animation_data_clear()
if win == 'af':
    for o in list(D.objects):
        if o.name == 'density-value' or o.name.startswith(('key-i-', 'key-k', 'key-smooth')): o.hide_render = True          # this page of the inspector has other buttons than the model's: the real picture lies on the bare plate there
    i = D.images['sockets']; W, H = i.size; a = np.empty(W * H * 4, np.float32); i.pixels.foreach_get(a); a = a.reshape(H, W, 4); a[int(H * (1 - 600 / 720)):int(H * (1 - 100 / 720)), int(W * 845 / 1120):] = 0; i.pixels.foreach_set(a.ravel()); i.update()
    for n, v in zip(('density', 'contrast', 'level'), (float(v) if not v.endswith('.json') else json.load(open(v))[0] for v in sys.argv[7:10])):
        c = D.objects[f'knob-{n}-cap']; still(c); c.rotation_euler.z = -(math.pi * 1.25 + v * math.pi * 1.5)
        for i in range(13): m = D.materials[f'knob-{n}-led{i}'].node_tree; m.animation_data_clear(); m.nodes['power'].outputs[0].default_value = float(i / 12 <= v + 1e-6)
    m = D.images.load(os.path.abspath(sys.argv[6])); m.colorspace_settings.name = 'Non-Color'
    for k in ('panel', 'plate'): n = D.materials[k].node_tree; n.animation_data_clear(); n.nodes['mat'].image = m; n.nodes['glow'].outputs[0].default_value = 0
    screens, panes, plates, extra = ['screen'], ['pane'], ['panel', 'plate'], ['pane-edge', 'screen-edge', 'picture-edge']; n = D.materials['screen'].node_tree; n.animation_data_clear(); n.nodes['power'].outputs[0].default_value = 0
else:
    K, KX, KY = .892, .0132, -.1494; q = float(win == 'fx-b')                                                             # its two layouts, as hero/scene/fx_window.py sets them
    for o in D.objects: still(o) if o.name.startswith(('fx-', 'veil')) else None
    g = D.objects; k = 1 + (K - 1) * q; lo = (KX * q, KY * q, -.078 * (1 - k)); j = k / K; r = g['fx-window']; r.location = (0, 0, 0); r.rotation_euler = (0, 0, 0); r.rotation_quaternion = (1, 0, 0, 0); r.scale = (1.35,) * 3
    for n in ('fx-back', 'fx-body', 'fx-header', 'fx-footer'): g[n].location = (0, 0, 0); g[n].scale = (1,) * 3
    g['fx-relief'].scale = (k,) * 3; g['fx-relief'].location = lo; g['fx-canvas-a'].scale = (k,) * 3; g['fx-canvas-a'].location = (lo[0], lo[1], 0); g['fx-canvas-b'].scale = (j,) * 3; g['fx-canvas-b'].location = (lo[0] - j * KX, lo[1] - j * KY, 0); g['fx-strip'].location = (0, .32 * (1 - q), -.12 * (1 - q))
    for o in g:
        if o.type == 'MESH': n = o.name; o.hide_render = n.startswith('veil') or (n.endswith('-a') or n == 'fx-mode-carve') and q > 0 or (n.endswith('-b') or n in ('fx-mode-draw', 'fx-strip.001')) and q < 1
    for n in ('fx-panel-a', 'fx-panel-b', 'fx-panel-b.001'): t = D.materials[n].node_tree; t.animation_data_clear(); t.nodes['glow'].outputs[0].default_value = 0
    for n in ('fx-screen-a', 'fx-screen-b'): t = D.materials[n].node_tree; t.animation_data_clear(); t.nodes['power'].outputs[0].default_value = 0
    screens, panes, plates, extra = ['fx-screen-' + win[-1]], ['fx-pane-' + win[-1]], ['fx-panel-a', 'fx-panel-b', 'fx-panel-b.001'], []
w = D.worlds.new('dark'); w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); b.inputs[0].default_value = (.055, .055, .06, 1); sc.world = w
for o in list(D.objects):
    if o.type == 'LIGHT': D.objects.remove(o)
def lamp(name, loc, to, size, power, color=(1, 1, 1)): o = rig.strip(name, loc, to, size, power, color); o.visible_camera = False; return o
lamp('front', (-3.5, 10.5, 13), (-1, 1.2, 0), (13, 2.2), 1500, (.90, .94, 1)); lamp('low', (4, -9.5, 7), (1, -2.6, 0), (9, 1.2), 420, (1, .80, .62)); lamp('side', (-11, 2, 6), (-3, 0, 0), (1.6, 9), 620, (.82, .88, 1)); sweep = lamp('sweep', (0, 2, 5), (0, 0, 0), (.9, 9), 260, (1, .93, .86))
me = D.meshes.new('spill'); x, y = WW * .30, HH * .26; me.from_pydata([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], [], [(0, 1, 2, 3)]); spill = D.objects.new('spill', me); sc.collection.objects.link(spill); spill.location.z = -.04 if win == 'af' else -.10          # what the lit screen throws on the metal round it; the camera does not see it
m = D.materials.new('spill'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (1, .42, .16, 1); e.inputs[1].default_value = 1.6; o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0], o.inputs[0]); me.materials.append(m)
spill.visible_camera = spill.visible_transmission = False
dark = D.collections.new('no lamp in the glass'); [dark.objects.link(D.objects[n]) for n in panes + screens]
for l in D.objects:
    if l.type == 'LIGHT' or l == spill:
        l.light_linking.receiver_collection = dark
        for o in dark.collection_objects: o.light_linking.link_state = 'EXCLUDE'
r = sc.render; r.resolution_x, r.resolution_y = 1080, 1920; r.engine = 'CYCLES'; r.use_persistent_data = True; r.threads_mode = 'FIXED'; r.threads = int(os.environ.get('THREADS', 4)); r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_mode = 'RGB'; r.film_transparent = False; r.use_motion_blur = False; r.use_compositing = r.use_sequencer = False
c = sc.camera; c.animation_data_clear(); c.data.animation_data_clear(); c.rotation_mode = 'QUATERNION'; c.parent = None; c.data.dof.focus_object = None; c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 36; c.data.shift_x = c.data.shift_y = 0


def look(i):
    pos, to, lens, roll, stop = cam.cam(name, i); c.location = pos; rig.aim(c, to, roll)
    if 'put' in S or 'still' in S or 'up' in S: z = (Vector(pos) - Vector(to)).normalized(); x = Vector((0, 1, 0)).cross(z).normalized(); c.rotation_quaternion = Matrix((x, z.cross(x), z)).transposed().to_quaternion() @ Quaternion((0, 0, 1), roll)          # rig.aim has no upright for a camera that looks straight at the window, and rolls one that moves round it
    c.data.lens = lens; d = c.data.dof; d.use_dof = stop > 0 and what == 'base'; d.aperture_fstop = stop or 8; d.focus_distance = (Vector(to) - c.location).length
    t = .42 if 'still' in S else i / S['n']; sweep.location = (-7 + 14 * t, 3.4, 5.2); rig.aim(sweep, (-5 + 10 * t, .4, 0)); bpy.context.view_layer.update()          # a softbox carried across


# the map: every material says where on the window it is: x and y (0 to 1), and 10 = plate, 5 = an empty socket in it, 20 = screen, 30 = anything else, plus its height
if what == 'map':
    for m in D.materials:
        if not m.node_tree or not m.users: continue
        t = m.node_tree; o = next((n for n in t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
        if not o or not o.inputs[0].links: continue
        n = lambda k: t.nodes.new('ShaderNode' + k); link = t.links.new; e = n('Emission'); g = n('NewGeometry'); s = n('SeparateXYZ'); link(g.outputs['Position'], s.inputs[0]); k = n('CombineXYZ')
        for i, (mul, add) in enumerate(((1 / WW, .5), (1 / HH, .5), (1, 10 if m.name in plates else 20 if m.name in screens else 30))):
            q = n('Math'); q.operation = 'MULTIPLY_ADD'; link(s.outputs[i], q.inputs[0]); q.inputs[1].default_value = mul; q.inputs[2].default_value = add; link(q.outputs[0], k.inputs[i])
            if i == 2 and m.name == 'plate': so = next(v for v in t.nodes if v.type == 'TEX_IMAGE' and v.image and v.image.name == 'sockets'); w2 = n('Math'); w2.operation = 'MULTIPLY_ADD'; link(so.outputs[0], w2.inputs[0]); w2.inputs[1].default_value = -5; link(q.outputs[0], w2.inputs[2]); link(w2.outputs[0], k.inputs[2])
        link(k.outputs[0], e.inputs[0]); link(e.outputs[0], o.inputs[0])
uv = what == 'map'; y = sc.cycles; y.samples = 1 if uv else spp; y.adaptive_min_samples = 0 if uv else min(9, spp); y.use_denoising = not uv; y.use_adaptive_sampling = not uv; y.pixel_filter_type = 'BOX' if uv else 'BLACKMAN_HARRIS'; y.filter_width = .01 if uv else 1.5
r.resolution_percentage = round(scale * (200 if uv else 100)); r.image_settings.color_depth = '32' if uv else '16'; r.image_settings.exr_codec = 'ZIP'; b.inputs[1].default_value = 0 if uv else .10
for n in panes + extra: D.objects[n].hide_render = D.objects[n].hide_render or uv or n not in panes
spill.hide_render = uv
if 'still' in S and win == 'af' and not uv:                              # a dial that is turned while the camera stands still: only the dial is rendered again, picture by picture (film3d.py lays it over picture 0)
    n = next(i for i in (7, 8, 9) if sys.argv[i].endswith('.json')); turn = json.load(open(sys.argv[n])); dial = ('density', 'contrast', 'level')[n - 7]
os.makedirs(out + '/' + name, exist_ok=True)
for i in frames:
    p = f'{out}/{name}/{i:04d}-{"uv" if uv else "base"}.exr'
    if os.path.exists(p): continue
    look(i); r.filepath = p[:-4] + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(p[:-4] + '.part.exr', p)
    d = c.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=1080, y=1920) @ c.matrix_world.inverted(); json.dump([list(v) for v in d], open(f'{out}/{name}/{i:04d}.json', 'w')); print('PLATE', p, flush=True)
if 'still' in S and win == 'af' and not uv:
    from bpy_extras.object_utils import world_to_camera_view as see
    x, y = ({'density': 62, 'contrast': 142, 'level': 222}[dial] / 1120 - .5) * WW, (.5 - 661.5 / 720) * HH; q = [see(sc, c, Vector((x + a, y + b, z))) for a in (-.33, .33) for b in (-.33, .33) for z in (0, .3)]
    r.use_border, r.use_crop_to_border = True, False; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = (f(v[i] for v in q) for i in (0, 1) for f in (min, max)); cap = D.objects[f'knob-{dial}-cap']
    for i, v in enumerate(turn):
        p = f'{out}/{name}/{i:04d}-dial.exr'
        if i and abs(v - turn[i - 1]) < 1e-4 or os.path.exists(p): continue
        cap.rotation_euler.z = -(math.pi * 1.25 + v * math.pi * 1.5)
        for j in range(13): D.materials[f'knob-{dial}-led{j}'].node_tree.nodes['power'].outputs[0].default_value = float(j / 12 <= v + 1e-6)
        r.filepath = p[:-4] + '.part.exr'; bpy.ops.render.render(write_still=True); os.replace(p[:-4] + '.part.exr', p); print('DIAL', i, round(v, 3), flush=True)
