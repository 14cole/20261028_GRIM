"""post_on_edge.py CHECKOUT [CHECKOUT ...] [GHZ=1] [BACK=5] [AT=0,.25] [ROUND=0] [SIZE=20,20,60] [PLATE=300,1000,15] [RWG=rwg.so] [EXACT=FILE.npz]: a flat plate (chord x, span y, thickness z in mm) with a small post on its upper side, BACK mm behind the front edge, drawn as ONE solid the way CAD writes it: its long front edge is one side of a triangle.
AT: where the post stands along the span, from the middle, over the span. The same shape is also drawn with one more corner on that edge, a tenth of the span beside the post: nothing may change by it.
How much of the upper front edge counts as an edge, and the levels: at azimuth 0 over elevation and at elevation 15 over azimuth. table: prints some.
SIZE: of the post in mm; with a height below 0 it is a pocket of that depth.
ROUND: the front edge is half round, in so many strips over the whole span.
RWG: compares with a full-wave solution (a solver of the reviewer, not part of GRIM), at 1 GHz about half a minute for each place. EXACT keeps it."""
import sys, os, subprocess, pathlib, warnings; warnings.simplefilter('ignore')
import numpy as np
opt = dict(a.split('=', 1) for a in sys.argv[1:] if '=' in a); trees = [a for a in sys.argv[1:] if '=' not in a and a != 'table']
if len(trees) > 1: sys.exit(max(subprocess.call([sys.executable, '-W', 'ignore', __file__, t, *(a for a in sys.argv[1:] if a not in trees)]) for t in trees))
tree = trees[0]; sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import mesh_estimate as m
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
from ghost_backend.assembly.line_expansion import _pol_unit_vectors
GHZ = [float(x) for x in opt.get('GHZ', '1').split(',')]; BACK = [float(x) * 1e-3 for x in opt.get('BACK', '5').split(',')]; AT = [float(x) for x in opt.get('AT', '0,.25').split(',')]
sx, sy, sz = (float(x) * 1e-3 for x in opt.get('SIZE', '20,20,60').split(',')); cx, cy, cz = (float(x) * 1e-3 for x in opt.get('PLATE', '300,1000,15').split(','))
ROUND = int(opt.get('ROUND', 0)); r = cz / 2 if ROUND else 0.; xf = cx / 2 - r      # the flat upper side ends at xf
def coarse(back, at, cut=None):
    """The plate and its post in as few triangles as CAD needs. cut: the long sides get one more corner there, the shape stays the same."""
    arc = [(xf + r * np.cos(x), cz / 2 + r * np.sin(x)) for x in np.linspace(-np.pi / 2, np.pi / 2, ROUND + 1)] if ROUND else [(cx / 2, 0.), (cx / 2, cz)]; line = np.array([(-cx / 2, 0.), *arc, (-cx / 2, cz)]); n = len(line); ys = [-cy / 2] + ([] if cut is None else [cut * cy]) + [cy / 2]; at3 = lambda k, y: np.array([line[k % n][0], y, line[k % n][1]]); t = []
    for k in [*range(n - 2), n - 1]:            # all sides but the upper one
        for u, v in zip(ys[:-1], ys[1:]): p, q, p2, q2 = at3(k, u), at3(k + 1, u), at3(k + 1, v), at3(k, v); t += [[p, q, p2], [p, p2, q2]]
    for y in (-cy / 2, cy / 2): t += [[at3(0, y), at3(k, y), at3(k + 1, y)][::1 if y > 0 else -1] for k in range(1, n - 1)]
    x1 = xf - back; x0 = x1 - sx; y0 = at * cy - sy / 2; a = np.array([[-cx / 2, -cy / 2], [xf, -cy / 2], [xf, cy / 2], [-cx / 2, cy / 2]]); b = np.array([[x0, y0], [x1, y0], [x1, y0 + sy], [x0, y0 + sy]]); z = lambda p, h: np.r_[p, h]
    for i in range(4):
        j = (i + 1) % 4; p, q = z(b[i], cz), z(b[j], cz); P, Q = z(b[i], cz + sz), z(b[j], cz + sz); row = [z(a[i], cz), *([z([a[i][0], cut * cy], cz)] if cut is not None and i in (1, 3) else []), z(a[j], cz)]
        t += [[u, v, q] for u, v in zip(row[:-1], row[1:])] + [[row[0], q, p], [p, q, Q], [p, Q, P]]
    B = [z(p, cz + sz) for p in b]; return np.array(t + [[B[0], B[1], B[2]], [B[0], B[2], B[3]]])
def fine(back, at, h):
    """The same shape in small triangles that fit together, for the full-wave solver."""
    x1 = cx / 2 - back; x0 = x1 - sx; y0 = at * cy - sy / 2
    def lines(*p):
        p = np.unique(np.round(p, 9)); return np.unique(np.round(np.concatenate([np.linspace(u, v, max(1, int(np.ceil((v - u) / h))) + 1) for u, v in zip(p[:-1], p[1:])]), 9))
    X, Y, Z = lines(-cx / 2, x0, x1, cx / 2), lines(-cy / 2, y0, y0 + sy, cy / 2), lines(0., cz, cz + sz); mid = [.5 * (g[1:] + g[:-1]) for g in (X, Y, Z)]; x, y, w = np.meshgrid(*mid, indexing='ij')
    here = (x > x0) & (x < x1) & (y > y0) & (y < y0 + sy); full = (w < cz) | here if sz > 0 else (w < cz) & ~(here & (w > cz + sz)); full = np.pad(full, 1); t = []; G = (X, Y, Z)
    for ax in range(3):
        for s in (0, 1):
            n = np.roll(full, 1 - 2 * s, axis=ax); i = np.argwhere(full & ~n) - 1; u, v = (ax + 1) % 3, (ax + 2) % 3; c = np.zeros((len(i), 4, 3)); c[:, :, ax] = G[ax][i[:, ax] + s][:, None]
            for k, (p, q) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): c[:, k, u] = G[u][i[:, u] + p]; c[:, k, v] = G[v][i[:, v] + q]
            if not s: c = c[:, ::-1]
            t += [c[:, [0, 1, 2]], c[:, [0, 2, 3]]]
    return np.concatenate(t)
el, az = np.arange(-60., 60.1, 2.5), np.arange(0., 180.1, 3.); E = np.radians(np.r_[el, np.full(len(az), 15.)]); A = np.radians(np.r_[np.zeros(len(el)), az]); looks = np.stack([np.cos(E) * np.cos(A), np.cos(E) * np.sin(A), np.sin(E)], 1); frame = m.to_axis_frame(np.eye(3))
def tab_levels(field, looks):
    """VV and HH in dBsm as the PO Solver tab writes them, vertical along z. The solver's own two are those about the tab's y axis."""
    own, tab = [p @ frame.T for p in _pol_unit_vectors(looks)], _pol_unit_vectors(looks @ frame.T); turn = np.array([[(a * b).sum(1) for b in tab] for a in own])
    both = np.einsum('ain,nab,bin->ni', turn, field[:, [0, 2, 2, 1]].reshape(-1, 2, 2), turn); return 20 * np.log10(np.abs(both) + 1e-12) + 10 * np.log10(4 * np.pi)
def levels(t, ghz): return tab_levels(MeshBody(MeshShape(m.to_axis_frame(t))).fields(looks @ frame, [ghz], workers=1)[:, 0], looks @ frame)
kept = opt.get('EXACT'); store = dict(np.load(kept)) if kept and os.path.exists(kept) else {}
def counts(t, ghz):
    """How much of the upper front edge counts, over its length; with ROUND of all edges at the rounded front."""
    e = MeshBody(MeshShape(m.to_axis_frame(t)), bounces=1).edges_at(np.array([ghz])); w = (e.share @ e.rungs)[:, 0]; front, y = m.to_axis_frame(np.array([[xf, 0., cz / 2] if ROUND else [cx / 2, 0., cz], [0., 1., 0.]])); d = e.middle - front; d -= (d @ y)[:, None] * y; q = (np.linalg.norm(d, axis=1) < (1.5 * r if ROUND else 2e-3)) & (np.abs(e.along @ y) > .99); return (w[q] * e.length[q]).sum() / cy
def full_wave(back, at, ghz):
    key = f'{ghz:g}_{1e3 * back:g}_{at:g}_{1e3 * sx:g}_{1e3 * sy:g}_{1e3 * sz:g}_{1e3 * cx:g}_{1e3 * cy:g}_{1e3 * cz:g}'
    if key not in store:
        import importlib.util; spec = importlib.util.spec_from_file_location('mom', str(pathlib.Path(opt['RWG']).with_name('mom.py'))); mom = importlib.util.module_from_spec(spec); spec.loader.exec_module(mom)
        v, h = _pol_unit_vectors(looks); f = mom.Mom(fine(back, at, .2998 / ghz / float(opt.get('PER', 9))), ghz, threads=2).fields(looks, v, h); store[key] = 20 * np.log10(np.abs(np.asarray(f)[:, :2]) + 1e-12) + 10 * np.log10(4 * np.pi)
        if kept: np.savez(kept, **store)
    return store[key]
for ghz in GHZ:
    for back in BACK:
        for at in AT:
            t = [coarse(back, at), coarse(back, at, at + .1)]; po = [levels(x, ghz) for x in t]; far = max(x.max() for x in po) - 30; near = np.maximum(*po) > far; d = np.abs(po[0] - po[1])
            print(f'{tree.rstrip("/").split("/")[-1]}, {ghz:g} GHz ({299.792458 / ghz:.0f} mm), {"post" if sz > 0 else "pocket"} {1e3 * back:g} mm behind the {"round " if ROUND else ""}front edge, {at:+.2f} of the span from the middle: that edge counts {counts(t[0], ghz):.2f} drawn in one piece, {counts(t[1], ghz):.2f} in two; levels within 30 dB of the peak, one against the other: ' + ', '.join(f'{n} over 3 dB {np.mean(d[:, k][near[:, k]] > 3):.0%}, most {d[:, k][near[:, k]].max():.1f} dB' for k, n in enumerate(('VV', 'HH'))), flush=True)
            if 'RWG' in opt:
                x = full_wave(back, at, ghz); near = x > x.max() - 30
                for n, y in zip(('one piece', 'two pieces'), po): print(f'     {n:10s} within 3 dB of full wave: ' + ', '.join(f'{q} {np.mean(np.abs(y - x)[:, k][near[:, k]] < 3):.0%} (typically {np.median(np.abs(y - x)[:, k][near[:, k]]):.1f} dB off)' for k, q in enumerate(('VV', 'HH'))))
                if 'table' in sys.argv:
                    for i in range(0, len(el), 4): print(f'       elevation {el[i]:+5.1f}: full wave VV {x[i, 0]:6.1f} HH {x[i, 1]:6.1f} | one piece {po[0][i, 0]:6.1f} {po[0][i, 1]:6.1f} | two pieces {po[1][i, 0]:6.1f} {po[1][i, 1]:6.1f}')
