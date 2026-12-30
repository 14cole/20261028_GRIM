"""two_fins_rwg.py OLD NEW RWG_SO GHZ BEVEL_DEG [per=9] [size=2.7]: two beveled fins at a right angle against a full-wave solution.
Full wave: RWG method of moments written for these reviews (EFIE, bare metal), not part of GRIM. RWG_SO is its compiled library (source: orchestration/cross_review/results/fifth_round/scripts/po/rwg.c).
Each fin: SIZE wavelengths long and wide, 0.1 wavelengths thick, flat bevels at front and rear. The physical-optics mesh has two triangles on each flat face, the full-wave mesh PER edges to a wavelength.
Looks between the fins, 5 to 85 degrees, at elevations 0, 15 and 30. Without bounces: the same with the first reflection and the edges only."""
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
import numpy as np

here = os.path.dirname(os.path.abspath(__file__))
option = lambda name, usual: float(next((a.split('=')[1] for a in sys.argv if a.startswith(name + '=')), usual))
ghz, bevel, per, size = float(sys.argv[4]), float(sys.argv[5]), option('per', 9), option('size', 2.7)
lam = .299792458 / ghz
C, T, inner = size * lam, .05 * lam, .3 * lam
w = T / np.tan(np.radians(bevel))
assert w < .45 * C
corners = [(0., 0.), (w, T), (C - w, T), (C, 0.), (C - w, -T), (w, -T)]      # (z, thickness)
az, el = (g.ravel() for g in np.meshgrid(np.radians(np.arange(5., 85.1, 2.5)), np.radians([0., 15., 30.])))
looks = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], 1)


def fins(across):
    """Both fins as triangles, with edges of up to ``across``; None for two triangles on each flat face."""
    pieces = lambda length: 1 if across is None else max(1, int(np.ceil(length / across)))
    top = [np.linspace(a, b, pieces(np.hypot(*np.subtract(b, a))) + 1)[:-1] for a, b in zip(corners[:3], corners[1:4])]
    top = np.concatenate(top + [[corners[3]]])
    under = top[1:-1][::-1] * [1, -1]
    ring = np.concatenate([top, under])
    n, steps = len(ring), pieces(C)
    s = np.linspace(inner, inner + C, steps + 1)
    at = np.stack([np.repeat(s[:, None], n, 1), np.repeat(ring[None, :, 1], steps + 1, 0), np.repeat(ring[None, :, 0], steps + 1, 0)], -1)
    p, q = at[:-1], at[1:]
    pn, qn = np.roll(p, -1, 1), np.roll(q, -1, 1)
    parts = [np.stack([p, pn, qn], 2).reshape(-1, 3, 3), np.stack([p, qn, q], 2).reshape(-1, 3, 3)]
    low = lambda i: (n - i) % n                                              # the point under point i of the top
    for end in (at[0], at[-1]):
        for i in range(len(top) - 1):
            a, b, c, d = end[i], end[i + 1], end[low(i + 1)], end[low(i)]
            # One triangle each at the front and the rear corner, two between them.
            parts += [np.array([[a, b, c]])] * (i + 1 < len(top) - 1) + [np.array([[a, c, d]])] * (i > 0)
    one = np.concatenate(parts)
    one = one[np.linalg.norm(np.cross(one[:, 1] - one[:, 0], one[:, 2] - one[:, 0]), axis=1) > 1e-12]
    from_middle = one.mean(axis=1) - np.array([inner + C / 2, 0, C / 2])
    normal = np.cross(one[:, 1] - one[:, 0], one[:, 2] - one[:, 0])
    # Convex: every triangle must look away from the middle.
    one = np.where((np.einsum('ij,ij->i', normal, from_middle) < 0)[:, None, None], one[:, ::-1], one)
    other = one[:, ::-1][:, :, [1, 0, 2]]
    return np.concatenate([one, other])


if sys.argv[-1] == 'po':
    tree = sys.argv[1]
    sys.path[:0] = [tree, tree + '/tools/GHOST']
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    for bounces in (None, 1):
        f = MeshBody(MeshShape(fins(None)), bounces=bounces).fields(looks, [ghz], workers=1)[:, 0, :2]
        np.save(sys.argv[2] + f'_{bounces}.npy', 20 * np.log10(np.maximum(abs(f), 1e-9)) + 10 * np.log10(4 * np.pi))
    sys.exit()

with tempfile.TemporaryDirectory() as folder:
    shutil.copy(sys.argv[3], os.path.join(folder, 'rwg.so'))
    code = os.path.join(here, '..', '..', 'cross_review', 'results', 'fifth_round', 'scripts', 'po', 'mom.py')
    shutil.copy(code if os.path.exists(code) else os.path.join(os.path.dirname(sys.argv[3]), 'mom.py'), folder)
    found = {}
    for number in (1, 2):
        out = os.path.join(folder, f'po{number}')
        subprocess.run([sys.executable, '-W', 'ignore', __file__, sys.argv[number], out, sys.argv[3], *sys.argv[4:], 'po'], check=True)
        name = sys.argv[number].rstrip('/').rsplit('/', 1)[-1]
        found[name], found[name + ', no bounces'] = np.load(out + '_None.npy'), np.load(out + '_1.npy')
    sys.path[:0] = [folder, sys.argv[2], sys.argv[2] + '/tools/GHOST']
    from mom import exact_mom
    fine = fins(lam / per)
    begun = time.time()
    exact, solver = exact_mom(fine, ghz, looks, threads=int(option('threads', 1)))
    print(f'{ghz:g} GHz, bevel {bevel:g} deg over {w / lam:.2f} wavelengths, fins of {size:g} wavelengths: full wave with {solver.N} unknowns, {solver.open} open sides, {time.time() - begun:.0f} s; peak {exact.max():.1f} dBsm')
del found[next(n for n in found if n.endswith('no bounces'))]
elevation = np.round(np.degrees(el))
for name, db in found.items():
    line = []
    for e in (0, 15, 30):
        for p, pol in enumerate(('VV', 'HH')):
            some = elevation == e
            off = db[some, p] - exact[some, p]
            mean = lambda x: 10 * np.log10((10 ** (x / 10)).mean())
            line.append(f'{e:g} {pol}: {np.median(off):+5.1f} dB, mean {mean(db[some, p]) - mean(exact[some, p]):+5.1f}, within 3 dB {(abs(off) <= 3).mean():4.0%}')
    print(f'  {name:18s} ' + ' | '.join(line) + f' | all within 3 dB {(abs(db - exact) <= 3).mean():.0%}')
