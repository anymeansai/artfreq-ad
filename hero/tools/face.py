"""A sleeping face, as ArtFreq gets it: MakeHuman's base mesh (CC0 1.0), eyes closed with its own rig, near = bright.

    python3 face.py <makehuman dir> <out.png> [turn degrees] [nod degrees]"""
import json, math, os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hand import Hand
from hand_depth import DepthCam, W, H


class Head:
    def __init__(s, d, groups=('body', 'helper-r-eye', 'helper-l-eye')):
        V, F, grp = [], [], None
        for l in open(f'{d}/base.obj'):
            if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
            elif l.startswith('g '): grp = l.split()[1] if len(l.split()) > 1 else ''
            elif l.startswith('f ') and grp in groups: F.append([int(x.split('/')[0]) - 1 for x in l.split()[1:]])
        V = np.array(V); sk = json.load(open(f'{d}/default.mhskel')); s.W = json.load(open(f'{d}/default_weights.mhw'))['weights']
        s.J = {k: V[v].mean(0) for k, v in sk['joints'].items()}; s.bones = sk['bones']; head = s.J[s.bones['head']['head']]
        F = [f for f in F if V[f, 1].min() > head[1] - 1.2]                      # the head and a bit of the neck
        use = np.unique([i for f in F for i in f]); re = {int(o): i for i, o in enumerate(use)}; s.V = V[use]; s.F = [[re[i] for i in f] for f in F]; s.index = re; s.head = head

    def turn(s, P, bone, axis, deg):
        """Rotates what hangs on a bone about the bone's own head, by its weights."""
        c = s.J[s.bones[bone]['head']]; w = np.zeros(len(P))
        for vi, x in s.W.get(bone, []):
            if int(vi) in s.index: w[s.index[int(vi)]] = x
        return P + w[:, None] * ((P - c) @ Hand.rot(np.array(axis, float), math.radians(deg)).T + c - P)


def sleeping(h, close=1.0, jaw=0.0):
    P = h.V.copy()
    for side in 'LR':
        P = h.turn(P, f'orbicularis03.{side}', (1, 0, 0), 26 * close); P = h.turn(P, f'orbicularis04.{side}', (1, 0, 0), -7 * close)
    return h.turn(P, 'jaw', (1, 0, 0), jaw)


def shoot(cam, h, P, yaw=0., nod=0., size=.86):
    c = h.head + np.array([0, .4, 0]); R = Hand.rot(np.array([0, 1., 0]), math.radians(yaw)) @ Hand.rot(np.array([1., 0, 0]), math.radians(nod)); P = (P - c) @ R.T
    y0, y1 = np.percentile(P[:, 1], 6), P[:, 1].max(); return cam.shoot(P, 0, (y0 + y1) / 2, (y1 - y0) / size)


if __name__ == '__main__':
    h = Head(sys.argv[1]); h.origin = h.head; cam = DepthCam(h); z = shoot(cam, h, sleeping(h), *(float(x) for x in sys.argv[3:5])); print('depth', np.nanmin(z), np.nanmax(z)); np.save(sys.argv[2][:-4] + '.npy', z)
    v = np.where(np.isnan(z), 0, (z - np.nanmin(z)) / (np.nanmax(z) - np.nanmin(z))); cv2.imwrite(sys.argv[2], (v * 255).astype(np.uint8))
