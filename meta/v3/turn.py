"""How far a dial is turned (0 to 1) in every picture of a shot, from the pointer's way in the filmed take.   python3 turn.py <takes> <take> <the shot's first picture> <pictures> <value at the start> <out.json>
A dial goes all the way in 240.5 points of the window; the numbers the plug-in shows agree (Density: 20 lines = .083, 482 lines = .707)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + '/..', HERE + '/../../demo', HERE + '/../../hero/tools']
import edit_h as e
takes, name, at, n, v0, out = sys.argv[1:]; t = e.Cuts(takes, name); y = [t.picture(int(at) + i)[1][1] for i in range(int(n))]; json.dump([round(float(v0) + (y[0] - v) / 240.5, 5) for v in y], open(out, 'w')); print(open(out).read())
