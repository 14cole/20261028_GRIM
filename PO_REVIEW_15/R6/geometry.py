"""Independent SI drawing and correspondence checks for the archived fin grids."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest.mock import patch
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
R = .1016
HALF = np.pi/96
# Degrees, radial span, tip z limits, tangential offset, tip thickness in meters.
DRAWING = {'A': (12., .0762, .0508/3, .2794/3, 0., .005),
           'B': (19., .2794/3, .0127, .1143, .015875/3, .004)}


def module(path):
    spec = spec_from_file_location('_geometry_' + path.stem, path)
    obj = module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def skin(z):
    rho = (.6096**2+R**2)/(2*R)
    u = np.maximum(np.asarray(z)-1.8288, 0.)
    return np.where(u == 0., R, R + np.sqrt(rho**2-u**2) - rho)


def contour(profile):
    r, z = profile.T
    assert np.all(np.diff(z) >= 0.) and z[0] == 0. and z[-1] == 2.4384
    np.testing.assert_allclose(r[z > 0.], skin(z[z > 0.]), atol=1.e-13, rtol=0.)
    disk = r[z == 0.]
    np.testing.assert_allclose(disk, np.linspace(0., R, len(disk)), atol=1.e-13, rtol=0.)


def lattice(case, span, chord=18, width=3):
    """Four drawings in a local radial, tangential and axial frame."""
    angle, reach, aft, fore, offset, thick = DRAWING[case]
    s = np.linspace(-.5, .5, width+1)[:, None]
    root = np.empty((width+1, chord+1, 3))
    tip = np.empty_like(root)
    root[..., 0] = R*np.cos(2*HALF*s)
    root[..., 1] = R*np.sin(2*HALF*s)
    root[..., 2] = np.linspace(.0508, .2032, chord+1)
    tip[..., 0] = R*np.cos(HALF) + reach
    tip[..., 1] = offset + thick*s
    tip[..., 2] = np.linspace(aft, fore, chord+1)
    t = np.linspace(0., 1., span+1)[:, None, None, None]
    points = (1-t)*root + t*tip
    angles = np.deg2rad(angle + np.arange(4)*90)
    return np.stack([points @ [[np.cos(a), np.sin(a), 0],
                                [-np.sin(a), np.cos(a), 0], [0, 0, 1]] for a in angles])


def quads(p):
    return np.stack((p[:, :-1, :-1], p[:, 1:, :-1], p[:, 1:, 1:], p[:, :-1, 1:]), axis=3)


def panels(grid):
    """Strip order with outward winding. T connects corners 0 and 2."""
    sides = np.stack([quads(grid[:, :, i]) for i in (0, -1)], axis=3)
    ends = np.stack([quads(grid[:, :, :, i]) for i in (0, -1)], axis=3)
    rows = np.concatenate([sides, ends], axis=2)
    rows[:, :, :18, 1] = rows[:, :, :18, 1][:, :, :, [2, 1, 0, 3]]
    rows[:, :, 18:, 0] = rows[:, :, 18:, 0][:, :, :, [2, 1, 0, 3]]
    return np.concatenate([rows.reshape(4, -1, 4, 3),
                           quads(grid[:, -1]).swapaxes(1, 2).reshape(4, -1, 4, 3)], axis=1).reshape(-1, 4, 3)


def boundary(sides):
    """Find the oriented open perimeter independently of the solver's mask."""
    xy, ix = np.unique(sides.reshape(-1, 3), axis=0, return_inverse=True)
    ix = ix.reshape(-1, 4)
    edges = np.stack([ix, np.roll(ix, -1, axis=1)], axis=-1).reshape(-1, 2)
    assert np.all(edges[:, 0] != edges[:, 1])
    keys, ids, n = np.unique(np.sort(edges, axis=1), axis=0, return_inverse=True, return_counts=True)
    assert len(xy)-len(keys)+len(sides) == 4 and n.max() == 2
    winding = np.bincount(ids.ravel(), weights=np.sign(edges[:, 0]-edges[:, 1]))
    np.testing.assert_array_equal(abs(winding), n == 1)
    trace = xy[keys[n == 1]]
    assert trace.shape == (168, 2, 3)
    return trace


def r4(case, trace, span):
    # Rebuild the R4 fin triangles only. The extra seam splits affect the wall.
    g = module(ROOT/'PO_REVIEW_6/R5/vehicle.py')
    with patch.dict(sys.modules, vehicle=g), patch.object(sys, 'path', sys.path.copy()):
        long = module(ROOT/'PO_REVIEW_6/R7/long.py')
        long.configure()
        fixture = module(HERE.parent/'R4/candidate.py')
        fixture.cylinder(long, case)
        fixture.widen_disk(long)
        contour(long.profile(16))
    expected = panels(lattice(case, span))
    worst = 0.
    for flip, tag in enumerate('TF'):
        with np.load(HERE.parent/f'R4/fields_6_10_16_{case}_{tag}.npz') as old:
            np.testing.assert_array_equal(old['root_xyz'], trace)
            assert old['triangles'] == 4176+2*len(expected)
            assert old['rows'] == (3*old['triangles']+192)//2
        tri = g.exterior('full', 6, bool(flip), pad=1)[g._fins].reshape(-1, 2, 3, 3)
        shared = (tri[:, 0, :, None] == tri[:, 1, None]).all(-1)
        # The common edge distinguishes the T and F labels even on flat panels.
        diag = tri[:, 0][shared.any(2)].reshape(-1, 2, 3)
        rest = np.stack([tri[:, 0][~shared.any(2)], tri[:, 1][~shared.any(1)]], axis=1)
        for i, vertices in enumerate((diag, rest)):
            ref = expected[:, (i ^ flip)::2]
            dist = np.minimum(*(np.linalg.norm(vertices-r, axis=-1).max(1)
                                for r in (ref, ref[:, ::-1])))
            worst = max(worst, dist.max())
    assert worst < 1.e-12
    return worst


def r3(case, grid, span):
    """Recover R3 one-arm labels from its archived meridian and mesh topology."""
    mesh = module(ROOT/'PO_REVIEW_9/R1/mesh.py')
    with np.load(HERE.parent/f'R3/{case}_{grid}.npz') as v:
        assert v['case'] == case and v['grid'] == grid and v['span_cells'] == span
        assert v['aft'] == 'cylinder' and v['nose'] == 'ogive'
        assert v['root_count'] == 32 and v['root_edges'] == 264 and v['M'] == 96
        assert v['roots'].shape == (4, 66, 108)
        m = v['meridian']
        np.testing.assert_array_equal(m[1, :-1], m[0, 1:])
        path = np.vstack([m[0, :1], m[1]])
        profile = np.column_stack([np.linalg.norm(path[:, :2], axis=1), path[:, 2]])
        contour(profile)
        lo, = np.flatnonzero(abs(path[:, 2]-.0508) < 1.e-12)
        np.testing.assert_allclose(profile[lo:lo+33, 0], R, rtol=0., atol=1.e-14)
        mesh.profile = lambda *args, **kwargs: (profile, lo)
        mesh.skin = skin
        wall, _, arm, ed, _, info = mesh.make(32, 96, swept=case == 'B', radial=span)
        np.testing.assert_allclose(wall[0, :, 0], m[0], atol=1.e-14, rtol=0.)
        assert info['panels'] == v['panels'] and info['unknowns'] == v['unknowns']
        f = info['fin_panels_per_arm']
        # Root IDs are stored in the order of the positive fin-edge labels.
        rows, slots = np.nonzero(ed[f:])
        labels = -ed[f:][rows, slots]
        np.testing.assert_array_equal(np.sort(labels)-1, v['root_ids'])
        endpoints = np.array([[0, 3], [1, 2], [0, 1], [3, 2]])
        neighbors = arm[f:][rows[:, None], endpoints[slots]]
        fi, fj = np.nonzero(np.isin(ed[:f], labels))
        np.testing.assert_array_equal(np.sort(ed[fi, fj]), np.sort(labels))
        trace = arm[fi[:, None], endpoints[fj]][np.argsort(ed[fi, fj])]
        np.testing.assert_allclose(trace, neighbors[np.argsort(labels)], rtol=0., atol=1.e-14)
    p = lattice(case, span, 32, 1)
    faces = np.concatenate([quads(q)[0].reshape(-1, 4, 3) for q in
                            (p[:, :, 0], p[:, :, -1], p[:, :, :, 0], p[:, :, :, -1], p[:, -1])])
    err = np.linalg.norm(faces-arm[:f], axis=-1).max()
    assert err < 1.e-13
    return np.concatenate([mesh.rotate(trace, j) for j in range(4)]), err


def geometry(case, z):
    assert case in DRAWING
    p = z['sides']
    assert p.shape == (2232, 4, 3) and z['ratio'].shape == (2, len(p))
    assert z['n_tri'] == 4176+4*len(p) and z['n_edges'] == (3*z['n_tri']+192)//2
    err = np.linalg.norm(p-panels(lattice(case, 12)), axis=-1).max()
    assert err < 1.e-12
    a, b, c, d = p.transpose(1, 0, 2)
    u, v = z['ratio']
    assert np.all((z['ratio'] > 0.) & (z['ratio'] < 1.))
    centers = np.stack([a+u[:, None]*(c-a), b+v[:, None]*(d-b)])
    np.testing.assert_allclose(z['points'], centers, atol=1.e-13, rtol=0.)
    trace = boundary(p)
    np.testing.assert_allclose(trace, z['root_xyz'], rtol=0., atol=1.e-11)
    span = 9 if case == 'A' else 11
    old_err = r4(case, z['root_xyz'], span)
    ref, err16 = r3(case, 'F871', 16)
    other, err24 = r3(case, 'S24', 24)
    np.testing.assert_array_equal(ref, other)
    # Both chords have an even cell count. Per fin, the two long root lines
    # share their endpoints and midpoints. The short ends use 3 vs 1 facets.
    vertices = lambda x: np.unique(x.reshape(-1, 3), axis=0)
    x, y = vertices(trace), vertices(ref)
    dist = np.linalg.norm(x[:, None]-y, axis=-1)
    common = int((dist.min(1) < 1.e-11).sum())
    assert len(x) == 168 and len(y) == 264 and common == 24
    # Compare every root vertex to all opposite mesh segments, in both directions.
    def gap(x, segments):
        base, end = segments.transpose(1, 0, 2)
        delta = end-base
        w = x[:, None]-base
        t = np.clip((w*delta).sum(-1)/(delta*delta).sum(-1), 0., 1.)
        return np.linalg.norm(w-t[..., None]*delta, axis=-1).min(1)
    dev = gap(x, ref)
    assert (dev > 1.e-11).sum() == 16 and gap(y, trace).max() < 1.e-11
    np.testing.assert_allclose(dev.max(), R*(np.cos(HALF/3)-np.cos(HALF)), atol=1.e-12, rtol=0.)
    return dict(case=case, span=12, R4_span=span, patches=len(p), root_edges=len(trace),
                R3_edges=len(ref), shared_vertices=common, root_end_gap_um=dev.max()*1.e6,
                R6_max_m=err, R4_max_m=old_err, F871_max_m=err16, S24_max_m=err24)


def check(case, z):
    row = geometry(case, z)
    extra = dict(L=1, T=1, F=1, Q=0, G=2)
    assert {k[:-4] for k in z if k.endswith('_dof')} == set(extra)
    for tag, n in extra.items():
        assert z[tag+'_dof'] == z['n_edges']-(4-n)*len(z['sides'])
        assert z[tag+'_root'].shape == (168, 18, 3, 2)
        assert z[tag+'_amp'].shape == (72, 3, 2)
    return row
