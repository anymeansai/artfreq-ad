"""Ad F's 3D models as Blender files, with their pictures packed inside: open, light, film.

    python3 save_models_f.py <passes.npz> <out dir> [<makehuman dir>]
    artfreq-fx-window.blend   ArtFreq FX's window (1.1.2): plates, keys, glass and canvas as separate objects, grouped in layers, in
                              Carve + Draw; the parts of the Carve layout are in it too, switched off (names ending in -a)
    artfreq-fx-song.blend     the whole scene of Ad F at frame 690: the song as a landscape with the face in it, window, camera, lights
    sleeping-face.blend       the face itself, eyes closed: MakeHuman's head (CC0), a plain mesh in metres"""
import argparse, os, sys
import bpy
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scene')]
import carve

passes, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
f = carve.Carve(argparse.Namespace(passes=passes, scale=1, spp=64, blur=True, low=16, noise=.02))


def save(name):
    bpy.ops.file.pack_all(); p = os.path.abspath(f'{out}/{name}.blend'); bpy.ops.wm.save_as_mainfile(filepath=p, compress=True, copy=True); print(name, round(os.path.getsize(p) / 1e6, 1), 'MB', len(bpy.data.objects), 'objects')


def drop(keep):
    for o in list(bpy.data.objects):
        if o not in keep and o.type not in ('CAMERA', 'LIGHT'): bpy.data.objects.remove(o)
    bpy.ops.outliner.orphans_purge(do_recursive=True)


f.frame(690); song = set(f.fx.coll.all_objects) - {f.photo_f[0]}; drop(song); save('artfreq-fx-song')
window = song - {f.rf.ob, f.rf.skin, f.scan_f}
for o in (*f.fx.groups.values(), *f.fx.modes.values()): o.animation_data_clear(); o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0)
f.fx.layout(1.); f.strip_glow.default_value = 1.5; f.fx.nodes['b']['fade'].default_value = 1; f.fx.nodes['b']['edge'].default_value = -1; f.fx.pane['b'].hide_render = False; drop(window); save('artfreq-fx-window')
if len(sys.argv) > 3:
    import face
    h = face.Head(sys.argv[3]); P = (face.sleeping(h) - h.head) * .1; drop(set()); [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; m = bpy.data.meshes.new('sleeping-face'); m.from_pydata([(x, -z, y) for x, y, z in P], [], h.F); m.shade_smooth()
    o = bpy.data.objects.new('sleeping-face', m); bpy.context.scene.collection.objects.link(o); d = o.modifiers.new('smooth', 'SUBSURF'); d.levels = d.render_levels = 2; bpy.ops.outliner.orphans_purge(do_recursive=True); save('sleeping-face')
