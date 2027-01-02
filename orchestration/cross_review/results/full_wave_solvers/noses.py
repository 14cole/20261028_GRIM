"""noses.py codex|grim TREE NOSE SIDES GHZ [uneven]: does the solver mesh a closed 84 in body with this nose? Mesh stage only.

NOSE is cone:LENGTH_m, ogive:LENGTH_m (tangent) or blunt:LENGTH_m (an ogive cut at 5 mm radius). The barrel has a radius of 76.2 mm.
"""
import os, sys
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
which, tree, nose, sides, freq, *uneven = sys.argv[1:]
kind, n = nose.split(":"); n, sides = float(n), int(sides); R, L = .0762, 2.1336
s = np.linspace(0, 1, 2 if kind == "cone" else 17)
if kind == "cone":
    r = R * s
else:
    rho = (R * R + n * n) / 2 / R
    r = np.sqrt(np.maximum(rho ** 2 - (n * (1 - s)) ** 2, 0)) + R - rho
line = list(zip(np.maximum(r, 0), L / 2 - n * s)); line[0] = (0, L / 2); line[-1] = (R, L / 2 - n)
if kind == "blunt":
    y = np.interp(.005, [a for a, _ in line], [b for _, b in line])
    line = [(0, y), (.005, y)] + [p for p in line if p[0] > .005]
line += [(R, -L / 2), (0, -L / 2)]
p = np.arange(sides) + (np.random.default_rng(3).uniform(-.3, .3, sides) if uneven else 0)
p = p * 2 * np.pi / sides
ring = lambda r, y: np.stack([r * np.sin(p), 0 * p + y, r * np.cos(p)], 1)
t = []
for (r0, y0), (r1, y1) in zip(line, line[1:]):
    a, b = ring(r0, y0), ring(r1, y1); a1, b1 = np.roll(a, -1, 0), np.roll(b, -1, 0)
    if r1 > 0: t.append(np.stack([a, b, b1], 1))
    if r0 > 0: t.append(np.stack([a, b1, a1], 1))
t, said = np.concatenate(t), []
for ghz in map(float, freq.split(",")):
    try:
        if which == "codex":
            sys.path.insert(0, tree)
            from fullwave import solve
            d = solve(t, [ghz], [0., 90.], [0.], plan=True, progress=None)[0]
            said.append(f"{ghz:g}: ok {d['dof']}")
        else:
            sys.path[:0] = [tree, tree + "/tools/GHOST"]
            from GRIM_Backend.po.calculation import full_wave as fw
            from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
            pass
            shape = MeshShape(t)
            e = fw.even(fw.skin_of(shape), fw.Size.of(shape).side(ghz))
            said.append(f"{ghz:g}: ok {fw._unknowns(e)[2]}")
    except Exception as x:
        said.append(f"{ghz:g}: REFUSED {str(x)[:60]}")
print(f"{which} {nose} {sides} {'uneven' if uneven else 'even'} | " + " | ".join(said), flush=True)
