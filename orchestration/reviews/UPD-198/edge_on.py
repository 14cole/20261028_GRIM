"""Lines seen edge-on, in two versions: a groove along the top of a box, one up a side wall, and both with an upright plate standing in the way.
edge_on.py CHECKOUT GROOVE.grim OUT.npz          builds and writes the parts' levels; then
edge_on.py compare OLD.npz NEW.npz"""
import sys
from pathlib import Path
import numpy as np
if sys.argv[1] != 'compare':
    tree = Path(sys.argv[1]).resolve(); [sys.path.insert(0, str(tree / p)) for p in ('tools/GHOST', '')]; sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'cross_review/results/second_round/scripts'))
    import warnings, tempfile; warnings.simplefilter('ignore')
    from GRIM_Backend.assembly.headless import Vehicle
    from ref import write, box, facet, read
    els = np.array([-1., -.26, -.25, -.1, -1e-6, 0., 1e-6, .1, .25, .26, 1., 5., 30.]); azs = np.unique(np.r_[np.arange(0., 360., 15.), [89., 89.7, 89.75, 89.9, 90.1, 90.25, 90.3, 91., 269., 269.75, 270.25, 271.]]); out = {'els': els, 'azs': azs}
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder); write(str(work / 'body.grim'), azs, els, [4.], np.full((len(azs), len(els), 1, 4), 1e-9 + 0j))
        mesh = np.asarray(box(.8, 1., .2, n=2)).reshape(-1, 3, 3); lo, hi = mesh.reshape(-1, 3).min(0), mesh.reshape(-1, 3).max(0)
        plate = np.asarray(box(.8, .02, .5, n=2)).reshape(-1, 3, 3); p0 = plate.reshape(-1, 3).min(0); plate = plate + [lo[0] - p0[0], hi[1] - .1 - p0[1], hi[2] - .01 - p0[2]]     # stands on the top, near +y, 0.49 m high
        # Seen from +x the plate is thin; seen from +y it hides the line on the top.
        lines = {'top': [[-.3, 0, hi[2]], [.3, 0, hi[2]]], 'side wall': [[hi[0], 0, lo[2] + .03], [hi[0], 0, hi[2] - .03]]}
        for name, tri in (('open', mesh), ('plate in the way', np.r_[mesh, plate])):
            facet(str(work / 'm.facet'), tri)
            for line, ends in lines.items():
                (work / 'line.csv').write_text('x,y,z\n' + '\n'.join(','.join(f'{v:.9g}' for v in e) for e in ends) + '\n'); v = Vehicle(str(work / 'body.grim'), str(work / 'm.facet'), units='meters'); v.add_line(sys.argv[2], str(work / 'line.csv')); v.build(str(work / 'built.grim'))
                out[f'{line}, {name}'] = np.asarray(read(str(work / 'built.grim'))[4])[:, :, 0, :2] - 1e-9
    np.savez(sys.argv[3], **out); print('built', tree.name)
else:
    a, b = (np.load(p) for p in sys.argv[2:4]); els, azs = a['els'], a['azs']; db = lambda x: 20 * np.log10(np.maximum(np.abs(x), 1e-9)) + 10 * np.log10(4 * np.pi); text = lambda v: '   none' if v < -120 else f'{v:7.1f}'
    for key in [k for k in a.files if k not in ('els', 'azs')]:
        x, y = a[key], b[key]; new = np.abs(x - y) > 1e-7 * np.maximum(np.abs(x), 1e-7); print(f'== {key}: {int(new.any(2).sum())} of {x.shape[0] * x.shape[1]} looks differ')
        if key.startswith('top'):
            off = np.abs(els) > .2501; print('   beyond 0.25 deg from edge-on all the same:', not new[:, off].any()); looks = [0., 45., 90., 180., 270.]
            print('   elevation            ', *(f'{e:7.4g}' for e in els)); [print(f'   azimuth {z:5g} {n} VV    ', *(text(v) for v in db(d[np.argmin(np.abs(azs - z)), :, 0]))) for z in looks for n, d in (('old', x), ('new', y))]
        else:
            n = np.cos(np.radians(azs))[:, None] * np.cos(np.radians(els))[None]; off = np.abs(np.degrees(np.arcsin(np.clip(n, -1, 1)))) > .2501; print('   beyond 0.25 deg from edge-on all the same:', not new[off].any())
            for e in (0., 5.): k = int(np.argmin(np.abs(els - e))); near = np.abs(azs - 90) < 16; print(f'   elevation {e:g}, azimuth   ', *(f'{z:7g}' for z in azs[near])); [print(f'                {n} VV    ', *(text(v) for v in db(d[near, k, 0]))) for n, d in (('old', x), ('new', y))]
