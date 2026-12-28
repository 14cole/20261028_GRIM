"""The same flat facets, once as single triangles and once cut into smaller ones, have to return the same: same_surface.py CHECKOUT [GHZ] [body=NAME;NAME]

CAD programs write a facet with three corners as one triangle. Bodies: a delta wing with a diamond section, a faceted flying wing, a bevelled fin, a
pointed wedge. The surface of both meshes is the same, so that any difference comes from how the solver reads the triangles. Said are the largest
difference in dB, where the return is within 40 dB of the strongest one, over all azimuths, and near the nose (azimuth 0) and the tail for each elevation.
"""
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(name, '1')
root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root / 'tools/GHOST'), str(root)]
import numpy as np

GHZ = next((float(part) for part in sys.argv[2:] if '=' not in part), 3.)
INCH = .0254


def faces(points, quads):
    """Triangles from faces with three or four corners, counterclockwise seen from outside; flat ones with four corners as two."""
    out = []
    for face in quads:
        p = [np.array(points[key], float) for key in face]
        out += [(p[0], p[i], p[i + 1]) for i in range(1, len(p) - 1)]
    return np.array(out)


def cut(mesh, times):
    for _ in range(times):
        a, b, c = mesh.swapaxes(0, 1)
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        mesh = np.concatenate([np.stack(t, 1) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return mesh


def bodies():
    out = {}
    for name, thick in (('delta wing, 4% thick', .02), ('delta wing, 8% thick', .04)):          # nose toward +x, 60 in long, span 60 in
        p = dict(N=(30, 0, 0), L=(-30, 30, 0), R=(-30, -30, 0), T=(-30, 0, 0), U=(0, 0, 60 * thick), D=(0, 0, -60 * thick))
        out[name] = faces(p, ['NLU', 'LTU', 'NUR', 'UTR', 'NDL', 'LDT', 'NRD', 'DRT'])
    p = dict(N=(24, 0, 0), L=(-16, 50, 0), R=(-16, -50, 0), K=(-6, 0, 0), U=(6, 0, 3.), D=(6, 0, -2.))
    out['faceted flying wing'] = faces(p, ['NLU', 'LKU', 'NUR', 'UKR', 'NDL', 'LDK', 'NRD', 'DRK'])
    p = dict(A=(20, 0, 0), B=(-10, 0, 0), C=(-10, 0, 14), D=(-4, 0, 14), P=(6, .5, 0), Q=(-7, .25, 14), S=(6, -.5, 0), W=(-7, -.25, 14))
    out['bevelled fin'] = faces(p, ['APQ', 'AQD', 'PBC', 'PCQ', 'AWS', 'ADW', 'SCB', 'SWC', 'DQC', 'DCW', 'ASB', 'ABP'])
    # A wing in three panels with slight bends between them, thick in the middle, tapered: every panel meets others at both ends.
    p = dict(A=(18, 0, 0), B=(10, 24, 1.5), C=(-8, 60, 2.5), D=(-14, 60, 2.5), E=(-18, 24, 1.5), F=(-18, 0, 0), T=(0, 0, 2.4), U=(-3, 24, 3.2), X=(0, 0, -1.6), Y=(-3, 24, .4),
             b=(10, -24, 1.5), c=(-8, -60, 2.5), d=(-14, -60, 2.5), e=(-18, -24, 1.5), u=(-3, -24, 3.2), y=(-3, -24, .4))
    out['wing in panels'] = faces(p, ['ABT', 'BUT', 'BCU', 'CDU', 'DEU', 'EFU', 'FTU', 'AXB', 'BXY', 'BYC', 'CYD', 'DYE', 'EYF', 'FYX',
                                      'ATb', 'bTu', 'bcu'[::-1], 'cdu'[::-1], 'deu'[::-1], 'eFu'[::-1], 'FuT', 'AbX', 'byX', 'bcy', 'cdy', 'dey', 'eFy', 'FXy'])
    # A cone and a tube of 12 flat sides, the cone as single triangles: the bends of 30 degrees are edges, or not, as in main.
    turn = np.radians(np.arange(0, 360, 360 / 48))
    ring = lambda x, r: np.stack([np.full(48, x), r * np.cos(turn), r * np.sin(turn)], 1)
    tip, one, two, end = np.array([30., 0, 0]), ring(0, 6), ring(-30, 6), np.array([-30., 0, 0])
    after = np.roll(np.arange(48), -1)
    out['cone and tube of 48 sides'] = np.array([t for i, j in enumerate(after) for t in ((tip, one[i], one[j]), (one[i], two[i], two[j]), (one[i], two[j], one[j]), (end, two[j], two[i]))])
    # A flat delta 2 in thick with round front edges (12 strips of 15 degrees) and a square rear end, its front cut off at 4 in: a face between two roundings.
    for name, back, span, step in (('flat delta, round front edges', 60., 30., 15.), ('narrow flat body, round sides', 60., 5., 15.)):
        lean = np.array([1., (span - 2) / back])                                              # along the left front edge, front to rear in (-x, y)
        lean /= np.linalg.norm(lean)
        t = np.radians(np.arange(0, 180 + step / 2, step))
        corner = lambda x, y, side: np.stack([np.full(len(t), x) + 0 * t, side * (y + np.sin(t) / lean[0]), np.cos(t)], 1)        # rim points in planes x = const
        rows = {(x, side): corner(x, y, side) for x, y in ((back / 2, 2.), (-back / 2, span)) for side in (1, -1)}
        f, g, h, k = rows[back / 2, 1], rows[-back / 2, 1], rows[back / 2, -1], rows[-back / 2, -1]
        parts = [(f[0], g[0], k[0]), (f[0], k[0], h[0]), (f[-1], h[-1], k[-1]), (f[-1], k[-1], g[-1])]                                # top and bottom
        for i in range(len(t) - 1):
            parts += [(f[i], f[i + 1], g[i + 1]), (f[i], g[i + 1], g[i]), (h[i], k[i + 1], h[i + 1]), (h[i], k[i], k[i + 1])]
        for x, one_, two, turned in ((back / 2, f, h, False), (-back / 2, g, k, True)):                                               # front and rear end
            ring = np.concatenate([one_, two[::-1]])
            middle = np.array([x, 0., 0.])
            for a_, b_ in zip(ring, np.roll(ring, -1, 0)):
                parts.append((middle, a_, b_) if turned else (middle, b_, a_))
        out[name] = np.array(parts)
    return out


def one(job):
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    name, times, elevation = job
    mesh = cut(bodies()[name], times) * INCH
    az = np.radians(np.arange(-180, 180.01, .5))
    el = math.radians(elevation)
    looks = np.stack([math.cos(el) * np.cos(az), math.cos(el) * np.sin(az), math.sin(el) * np.ones_like(az)], 1)
    body = MeshBody(MeshShape(mesh))
    return job, np.abs(body.fields(looks, [GHZ], workers=1)[:, 0, :2]), float(np.degrees(getattr(body.shape, 'edge_lean', np.zeros(1))).max()), len(mesh)


if __name__ == '__main__':
    level = lambda field: 10 * np.log10(4 * np.pi * np.maximum(field, 1e-9) ** 2)
    elevations = (0., 1., 3.)
    only = next((part[5:].split(';') for part in sys.argv[2:] if part.startswith('body=')), None)
    names = [name for name in bodies() if not only or name in only]
    jobs = [(name, times, el) for name in names for el in elevations for times in (0, 2, 3)]
    with ProcessPoolExecutor(3) as pool:
        done = {row[0]: row[1:] for row in pool.map(one, jobs)}
    az = np.arange(-180, 180.01, .5)
    print(f'{GHZ:g} GHz; largest difference in dB between single triangles | cut in 16, and the ones cut in 64')
    for name in names:
        for el in elevations:
            best = done[name, 3, el][0]
            strong = best.max() / 100
            line = f'{name:24s} elevation {el:g}: '
            for times in (0, 2):
                found, lean, count = done[name, times, el]
                off = np.abs(level(found) - level(best))
                off[(found < strong) & (best < strong)] = 0
                nose, tail = np.abs(az) <= 10, np.abs(az) >= 170
                line += f'{count:4d} triangles, lean up to {lean:4.2f} deg: all around {off.max():5.2f}, nose {off[nose].max():5.2f}, tail {off[tail].max():5.2f}   '
            at = np.flatnonzero(np.abs(az) < .01)[0]
            line += f'| straight at the nose {level(done[name, 0, el][0][at, 0]):.1f}/{level(done[name, 0, el][0][at, 1]):.1f} dBsm, in small ones {level(best[at, 0]):.1f}/{level(best[at, 1]):.1f}'
            print(line)
