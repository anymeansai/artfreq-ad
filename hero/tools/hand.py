"""A right hand to pose, from MakeHuman's base mesh and rig (CC0 1.0), and its depth picture: near =
bright. The depth picture is what ArtFreq gets to play."""
import json, os, sys, math
import numpy as np

FING = {f: [f'finger{f}-{k}.R' for k in (1, 2, 3)] for f in (1, 2, 3, 4, 5)}


class Hand:
    def __init__(s, d):
        V, F = [], []; grp = None
        for l in open(f'{d}/base.obj'):
            if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
            elif l.startswith('g '): grp = l.split()[1] if len(l.split()) > 1 else ''
            elif l.startswith('f ') and grp == 'body': F.append([int(x.split('/')[0]) - 1 for x in l.split()[1:]])
        V = np.array(V); sk = json.load(open(f'{d}/default.mhskel')); W = json.load(open(f'{d}/default_weights.mhw'))['weights']
        J = {k: V[v].mean(0) for k, v in sk['joints'].items()}
        names = ['lowerarm01.R', 'lowerarm02.R', 'wrist.R'] + [f'metacarpal{i}.R' for i in (1, 2, 3, 4)] + [b for f in FING.values() for b in f]
        s.bones = names; w = np.zeros((len(V), len(names)))
        for i, n in enumerate(names):
            for vi, x in W.get(n, []): w[int(vi), i] = x
        F = [f for f in F if all(w[i].sum() > .5 for i in f)]
        use = np.unique([i for f in F for i in f]); re = {int(o): i for i, o in enumerate(use)}
        s.V = V[use]; s.F = [[re[i] for i in f] for f in F]; w = w[use]; s.w = w / w.sum(1, keepdims=True)
        s.head = {n: J[sk['bones'][n]['head']] for n in names}; s.tail = {n: J[sk['bones'][n]['tail']] for n in names}
        s.parent = {n: sk['bones'][n]['parent'] for n in names}
        # the hand's own frame: u towards the middle finger's root, n out of the palm, r = across (thumb side)
        wr = s.head['wrist.R']; u = s.head['finger3-1.R'] - wr; u /= np.linalg.norm(u)
        a = s.head['finger2-1.R'] - s.head['finger5-1.R']; r = a - u * (a @ u); r /= np.linalg.norm(r); n = np.cross(u, r)
        s.frame = np.stack([r, u, n]); s.origin = wr; s.scale = 1 / np.linalg.norm(s.tail['finger3-3.R'] - wr)

    @staticmethod
    def rot(axis, a):
        x, y, z = axis / np.linalg.norm(axis); c, q = math.cos(a), math.sin(a); C = 1 - c
        return np.array([[c + x * x * C, x * y * C - z * q, x * z * C + y * q], [y * x * C + z * q, c + y * y * C, y * z * C - x * q], [z * x * C - y * q, z * y * C + x * q, c + z * z * C]])

    def pose(s, curl, spread=(0, 0, 0, 0, 0), bend=0.0, thumb=(0, 0)):
        """curl[f] = (knuckle, middle, tip) in degrees towards the palm for fingers 1..5; spread in
        degrees away from the middle finger; bend = the wrist, back is positive."""
        r, u, n = s.frame; M = {}
        def local(b):
            if b == 'wrist.R': return s.rot(r, math.radians(-bend))
            if b.startswith('finger'):
                f, k = int(b[6]), int(b[8]) - 1; d = s.tail[b] - s.head[b]; d /= np.linalg.norm(d)
                ax = np.cross(d, n) if f > 1 else s.thumb_axis(d)
                R = s.rot(ax, -math.radians(curl[f - 1][k]))
                if k == 0: R = s.rot(n, math.radians(spread[f - 1])) @ R
                if f == 1 and k == 0: R = s.rot(u, math.radians(thumb[0])) @ s.rot(n, math.radians(thumb[1])) @ R
                return R
            return np.eye(3)
        def world(b):
            if b in M: return M[b]
            p = s.parent[b]; h = s.head[b]; R = local(b); A = np.eye(4); A[:3, :3] = R; A[:3, 3] = h - R @ h
            M[b] = (world(p) if p in s.bones else np.eye(4)) @ A; return M[b]
        P = np.zeros((len(s.V), 3)); H = np.c_[s.V, np.ones(len(s.V))]
        for i, b in enumerate(s.bones): P += s.w[:, i:i + 1] * (H @ world(b).T)[:, :3]
        return (P - s.origin) @ s.frame.T * s.scale      # x across, y along the fingers, z out of the palm; the hand is 1 long

    def thumb_axis(s, d):
        r, u, n = s.frame; ax = np.cross(d, r * -.6 + n * .8); return ax


if __name__ == '__main__':
    import bpy
    d, out = sys.argv[1:3]; h = Hand(d); print(len(h.V), len(h.F), {k: np.round((h.head[k] - h.origin) @ h.frame.T * h.scale, 2) for k in ('finger1-1.R', 'finger2-1.R', 'finger5-1.R')})
    poses = {'rest': h.pose([(0, 0, 0)] * 5), 'spread': h.pose([(0, 0, 0), (-4, 4, 4), (-6, 4, 4), (-4, 4, 4), (-4, 4, 4)], (0, 9, 1, -7, -16)), 'curl': h.pose([(15, 25, 20)] + [(55, 70, 40)] * 4)}
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 8; sc.render.resolution_x = 500; sc.render.resolution_y = 600
    m = bpy.data.materials.new('m'); 
    for i, (k, P) in enumerate(poses.items()):
        for j, ang in enumerate((0, 90)):
            me = bpy.data.meshes.new(k); me.from_pydata(P.tolist(), [], h.F); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
            o = bpy.data.objects.new(k, me); sc.collection.objects.link(o); o.modifiers.new('s', 'SUBSURF').render_levels = 2; o.location = (i * 1.3, -j * 1.7, 0); o.rotation_euler = (0, math.radians(ang), 0)
    l = bpy.data.lights.new('l', 'SUN'); l.energy = 3; lo = bpy.data.objects.new('l', l); lo.rotation_euler = (.6, -.5, 0); sc.collection.objects.link(lo)
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 4.2; co = bpy.data.objects.new('c', c); co.location = (1.3, -.5, 5); sc.collection.objects.link(co); sc.camera = co
    w = bpy.data.worlds.new('w'); sc.world = w; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
