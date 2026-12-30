"""search_time.py CHECKOUT [ROWS_MM=10] [SIDES=180]: how long the edges of a rocket of four touching solids take to find, and how much memory, at low frequencies with a fine mesh.
A nose, two tubes and a tail, 3 m long and 0.3 m wide; the second tube stands out by 2 mm. The search beside a joint looks at every triangle within 0.1 wavelengths, so low frequencies with a fine mesh are its worst case."""
import os, sys, time, resource
for n in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'): os.environ.setdefault(n, '1')
tree = sys.argv[1]; sys.path[:0] = [tree, tree + '/tools/GHOST']
import numpy as np
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
rows, sides = float(sys.argv[2]) / 1e3 if len(sys.argv) > 2 else .01, int(sys.argv[3]) if len(sys.argv) > 3 else 180
def turned(line):
    fine = [line[0]]
    for p, q in zip(np.array(line, float), np.array(line[1:], float)):
        m = 1 if abs(p[1] - q[1]) < 1e-9 else int(np.ceil(np.linalg.norm(q - p) / rows)); fine += [p + (q - p) * (i + 1) / m for i in range(m)]
    l = np.array(fine); turn = 2 * np.pi * np.arange(sides) / sides; at = np.stack([l[:, None, 0] * np.cos(turn), l[:, None, 0] * np.sin(turn), np.repeat(l[:, 1:], sides, 1)], -1)
    a, b, c, d = at[:-1], np.roll(at, -1, 1)[:-1], at[1:], np.roll(at, -1, 1)[1:]; t = np.concatenate([np.stack([a, c, d], 2).reshape(-1, 3, 3), np.stack([a, d, b], 2).reshape(-1, 3, 3)])
    t = t[np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 1e-14]; return t if np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() > 0 else t[:, ::-1]
R = .15; rho = (R * R + .64) / (2 * R); nose = [(0. if i == 0 else np.sqrt(rho ** 2 - (.8 - v) ** 2) - (rho - R), 3. - v) for i, v in enumerate(np.linspace(0, .8, 9))]
body = np.concatenate([turned(l) for l in ([*nose, (0, 2.2)], [(0, 2.2), (R, 2.2), (R, 1.2), (0, 1.2)], [(0, 1.2), (R + .002, 1.2), (R + .002, .5), (0, .5)], [(0, .5), (R, .5), (R, 0), (0, 0)])])
t = time.process_time(); shape = MeshShape(body); mesh = MeshBody(shape, bounces=1); mesh.edges_at(np.array([20.])); print(f'{tree.split("/")[-1]}: {len(body)} triangles, prepared in {time.process_time() - t:.1f} s', flush=True)
for f in (3., 1., .3, .1):
    t = time.process_time(); edges = mesh.edges_at(np.array([f])); print(f'  {f:g} GHz: {time.process_time() - t:6.1f} CPU s, {len(edges.length)} pieces of edge, most memory so far {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MiB', flush=True)
