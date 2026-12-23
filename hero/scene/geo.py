"""Mesh builders for the 3D ArtFreq window. Units: 100 points of the plug-in's window = 1 Blender
unit. The window is centred on the origin, x right, y up, z towards the viewer (its top face at 0)."""
import math
import bmesh, bpy
import numpy as np

W, H = 1120.0, 720.0
def X(px): return (px - W / 2) / 100.0
def Y(py): return (H / 2 - py) / 100.0


def link(ob, coll=None):
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def outline(x0, y0, x1, y1, radii, n=8):
    """Rounded rectangle, counter-clockwise from the bottom left. Every outline with the same n has
    the same number of points, so two of them can be bridged point by point."""
    tl, tr, br, bl = radii
    pts = []
    for (cx, cy, r, a0) in ((x0 + bl, y0 + bl, bl, 180), (x1 - br, y0 + br, br, 270), (x1 - tr, y1 - tr, tr, 0), (x0 + tl, y1 - tl, tl, 90)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def inset(rect, radii, d):
    x0, y0, x1, y1 = rect
    return (x0 + d, y0 + d, x1 - d, y1 - d), tuple(max(r - d, 1e-4) for r in radii)


def finish(bm, name, mats, coll, uv='window', sharp=32):
    me = bpy.data.meshes.new(name)
    lay = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        f.smooth = True
        for l in f.loops:
            c = l.vert.co
            l[lay].uv = ((c.x * 100 + W / 2) / W, (c.y * 100 + H / 2) / H)
    bm.normal_update()
    bm.to_mesh(me); bm.free()
    me.set_sharp_from_angle(angle=math.radians(sharp))
    for m in mats: me.materials.append(m)
    return link(bpy.data.objects.new(name, me), coll)


def slab(name, rect_px, z0, z1, mats, radii_px=(6, 6, 6, 6), bevel=0.012, hole_px=None, hole_r=8.0, coll=None, n=8, seg=4):
    """A bevelled plate over a rectangle of the window (points: x, y, w, h). mats = (top, side).
    With hole_px the plate has a rounded opening with a bevelled edge."""
    px, py, pw, ph = rect_px
    rect = (X(px), Y(py + ph), X(px + pw), Y(py))
    radii = tuple(r / 100 for r in radii_px)
    bm = bmesh.new()

    def ring(r, rad, z): return [bm.verts.new((x, y, z)) for x, y in outline(*r, rad, n)]
    def bridge(a, b, mi):
        m = len(a)
        for i in range(m):
            f = bm.faces.new((a[i], a[(i + 1) % m], b[(i + 1) % m], b[i])); f.material_index = mi

    def edge(r0, rad0, sign):
        rings = [ring(r0, rad0, z0), ring(r0, rad0, z1 - bevel)]
        for k in range(1, seg + 1):
            a = math.pi / 2 * k / seg
            r, rad = inset(r0, rad0, sign * bevel * (1 - math.cos(a)))
            rings.append(ring(r, rad, z1 - bevel + bevel * math.sin(a)))
        for a, b in zip(rings[:-1], rings[1:]): bridge(a, b, 1) if sign > 0 else bridge(b, a, 1)
        return rings

    outer = edge(rect, radii, 1)
    if hole_px is None:
        bm.faces.new(outer[-1]).material_index = 0
        bm.faces.new(list(reversed(outer[0]))).material_index = 1
    else:
        hx, hy, hw, hh = hole_px
        inner = edge((X(hx), Y(hy + hh), X(hx + hw), Y(hy)), (hole_r / 100,) * 4, -1)
        bridge(outer[-1], inner[-1], 0)
        bridge(inner[0], outer[0], 1)
    return finish(bm, name, mats, coll)


def plane(name, rect_px, z, mat, coll=None, radii_px=(0.01,) * 4, own_uv=False, n=8):
    px, py, pw, ph = rect_px
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((x, y, z)) for x, y in outline(X(px), Y(py + ph), X(px + pw), Y(py), tuple(r / 100 for r in radii_px), n)])
    ob = finish(bm, name, [mat], coll)
    if own_uv:
        uv = ob.data.uv_layers[0].data
        for l in ob.data.loops:
            c = ob.data.vertices[l.vertex_index].co
            uv[l.index].uv = ((c.x - X(px)) / (pw / 100), (c.y - Y(py + ph)) / (ph / 100))
    return ob


def lathe(name, profile, mats, mat_of=None, steps=192, coll=None, knurl=None):
    """Turn (r, z) points round the z axis. knurl = (r_index_from, r_index_to, teeth, depth)."""
    bm = bmesh.new()
    rings = []
    for k, (r, z) in enumerate(profile):
        if r < 1e-6:
            rings.append([bm.verts.new((0, 0, z))]); continue
        ring = []
        for i in range(steps):
            a = 2 * math.pi * i / steps
            rr = r
            if knurl and knurl[0] <= k <= knurl[1]:
                rr -= knurl[3] * (0.5 + 0.5 * math.cos(a * knurl[2])) ** 2
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        rings.append(ring)
    for k, (a, b) in enumerate(zip(rings[:-1], rings[1:])):
        mi = mat_of(k) if mat_of else 0
        for i in range(steps):
            j = (i + 1) % steps
            if len(b) == 1: f = bm.faces.new((a[i], a[j], b[0]))
            elif len(a) == 1: f = bm.faces.new((a[0], b[j], b[i]))
            else: f = bm.faces.new((a[i], a[j], b[j], b[i]))
            f.material_index = mi
    return finish(bm, name, mats, coll, sharp=28)


def arc_bar(name, radius, width, a0, a1, z0, z1, mat, coll=None, steps=10):
    """A small round-ended bar along an arc (angles clockwise from 12 o'clock, as JUCE has them)."""
    bm = bmesh.new()
    pts = []
    hw = width / 2
    def at(r, a): return (r * math.sin(a), r * math.cos(a))
    for i in range(steps + 1): pts.append(at(radius + hw, a0 + (a1 - a0) * i / steps))
    c = at(radius, a1); base = math.atan2(*reversed((math.sin(a1), math.cos(a1))))
    for i in range(1, 8):
        t = base - math.pi * i / 8
        pts.append((c[0] + hw * math.cos(t), c[1] + hw * math.sin(t)))
    for i in range(steps + 1): pts.append(at(radius - hw, a1 + (a0 - a1) * i / steps))
    c = at(radius, a0); base = math.atan2(*reversed((-math.sin(a0), -math.cos(a0))))
    for i in range(1, 8):
        t = base - math.pi * i / 8
        pts.append((c[0] + hw * math.cos(t), c[1] + hw * math.sin(t)))
    pts.reverse()
    b = min(hw * 0.5, (z1 - z0) * 0.5)
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]
    hi = [bm.verts.new((x, y, z1 - b)) for x, y in pts]
    m = len(pts)
    top = []
    for i, (x, y) in enumerate(pts):   # shrink towards the outline's own normal
        x0, y0 = pts[i - 1]; x1, y1 = pts[(i + 1) % m]
        nx, ny = -(y1 - y0), (x1 - x0); l = math.hypot(nx, ny) or 1
        top.append(bm.verts.new((x + nx / l * b * 0.7, y + ny / l * b * 0.7, z1)))
    for a, c2 in ((lo, hi), (hi, top)):
        for i in range(m): bm.faces.new((a[i], a[(i + 1) % m], c2[(i + 1) % m], c2[i]))
    bm.faces.new(top)
    return finish(bm, name, [mat], coll)
