"""Blocks with small rounded edges against the same block with sharp ones.  usage: rounded_block.py CHECKOUT [GHZ ...]

A block of 4 x 1.5 x 0.6 in with 1/16 in roundings, and one of 12 x 8 x 2 in with 1/8 in, in 2, 3, 6 and 12 steps. The radar sees roundings of less than a
tenth of a wavelength as edges, so every one should be near the sharp block (which main and the new version treat alike). Looks all around, 0 to 60 degrees up.
"""
import sys
from pathlib import Path
T = Path(sys.argv[1]); sys.path[:0] = [str(T), str(T/'tools/GHOST')]
import numpy as np
INCH = .0254
def block(size, r, n, cells=6):
    """The box around a ball of radius r moved over a smaller box: each face of a cube with n steps in the roundings."""
    half = np.asarray(size, float)*INCH/2; r = r*INCH; out = []
    for axis in range(3):
        for sign in (1., -1.):
            u, v = (axis+1) % 3, (axis+2) % 3
            if r:
                a = np.linspace(-np.pi/4, np.pi/4, n+1); t = np.tan(a); low, high = t[t < -1e-9], t[t > 1e-9]; mid = lambda h: np.linspace(-1, 1, cells+1)*(h-r)
                grid = lambda h: np.r_[[(-(h-r), x) for x in low], [(x, 0.) for x in mid(h)], [((h-r), x) for x in high]]
            else: grid = lambda h: np.array([(x, 0.) for x in np.linspace(-h, h, cells+1)])
            gu, gv = grid(half[u]), grid(half[v]); P = np.zeros((len(gu), len(gv), 3))
            for i, (cu, tu) in enumerate(gu):
                for j, (cv, tv) in enumerate(gv):
                    d = np.zeros(3); d[axis], d[u], d[v] = sign, tu, tv; d /= np.linalg.norm(d); c = np.zeros(3); c[axis], c[u], c[v] = sign*(half[axis]-r), cu, cv; P[i, j] = c+r*d
            for i in range(len(gu)-1):
                for j in range(len(gv)-1):
                    q = P[i, j], P[i+1, j], P[i+1, j+1], P[i, j+1]
                    for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])): out.append(tri if sign > 0 else tri[::-1])
    out = np.array(out); area = np.linalg.norm(np.cross(out[:, 1]-out[:, 0], out[:, 2]-out[:, 0]), axis=1); return out[area > 1e-16]
if __name__ == '__main__':
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    az, el = np.meshgrid(np.radians(np.arange(0, 91, 5.)), np.radians([0., 10., 25., 60.]), indexing='ij'); looks = np.stack([np.cos(el)*np.cos(az), np.cos(el)*np.sin(az), np.sin(el)], -1).reshape(-1, 3)
    for size, r in (((4, 1.5, .6), 1/16), ((12, 8, 2), 1/8)):
        for ghz in [float(x) for x in sys.argv[2:]] or [1.5, 3., 6., 10.]:
            field = lambda n, r=r: MeshBody(MeshShape(block(size, r, n)), bounces=1).fields(looks, [ghz], workers=1)[:, 0, :2]
            right = field(1, 0.); level = lambda f: 10*np.log10(4*np.pi*np.maximum(np.abs(f)**2, 1e-30)); some = level(right) > level(right).max(axis=0)-25
            told = []
            for n in (2, 4, 6, 12):
                got = field(n); off = level(got)-level(right); told.append(' '.join(f'{10*np.log10((np.abs(got[some[:, p], p])**2).mean()/(np.abs(right[some[:, p], p])**2).mean()):+5.1f} {100*np.mean(np.abs(off[some[:, p], p]) < 3):3.0f}%' for p in (0, 1)))
            print(f'{T.name} block {size} in, rounding {r:g} in = {r*INCH/(.299792458/ghz):.3f} wavelength, {ghz:g} GHz, less the sharp block, mean dB and share within 3 dB, VV HH | '+' | '.join(f'{n} steps {x}' for n, x in zip((2, 4, 6, 12), told)), flush=True)
