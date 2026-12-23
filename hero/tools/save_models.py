"""The 3D models as Blender files, with their pictures packed inside: open, light, film.

    python3 save_models.py <film.npz> <out dir>
    artfreq-window.blend   the plug-in's window (1.1.2): plates, keys, knobs, glass and canvas as separate objects, grouped in layers
    artfreq-drop.blend     the whole scene of Ad E at frame 294: the window apart, the hand, camera, lights, studio"""
import argparse, os, sys
import bpy
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scene'))
import shots

film, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
f = shots.Film(argparse.Namespace(film=film, scale=1, spp=64, blur=True))


def save(name):
    bpy.ops.file.pack_all(); p = os.path.abspath(f'{out}/{name}.blend'); bpy.ops.wm.save_as_mainfile(filepath=p, compress=True, copy=True); print(name, round(os.path.getsize(p) / 1e6, 1), 'MB')


f.w.state('final'); f.set(294); f.move(294, 294, 294); save('artfreq-drop')
keep = set(f.w.coll.all_objects) - {f.ridges.ob, f.ridges.skin, f.bundle.ob, f.ring, f.head, f.floor, *(o for o, _ in f.sheets)}
for e in f.w.groups.values(): e.animation_data_clear(); e.location = (0, 0, 0); e.rotation_euler = (0, 0, 0)
for o in f.w.keys.values(): o.animation_data_clear(); o.location.z = 0
for k in f.w.knobs.values(): k.root.animation_data_clear(); k.root.location.z = 0
f.w.knobs['density'].set(2 / 3)
for o in list(bpy.data.objects):
    if o not in keep and o.type not in ('CAMERA', 'LIGHT'): bpy.data.objects.remove(o)
bpy.ops.outliner.orphans_purge(do_recursive=True); save('artfreq-window')
