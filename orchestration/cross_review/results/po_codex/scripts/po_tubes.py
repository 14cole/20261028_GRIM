"""po_tubes.py CHECKOUT GHZ [ELEVATION]: are the bounces of the example rocket sampled finely enough? Levels with GRIM's own start size, with tubes 2 and 4 times finer, and with splits that allow half or a quarter of the bend; the same for the mesh with every triangle cut in four."""
import sys, time
from pathlib import Path
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
import numpy as np
from GRIM_Backend.po.calculation import mesh_estimate as m
from GRIM_Backend.geometry.surface import read_surface_blocks
from ghost_backend.assembly.fields import radar_frame_basis
ghz = float(sys.argv[2]); el = [float(sys.argv[3]) if len(sys.argv) > 3 else 10.]; az = np.arange(0., 360., 2.)
t, block, names = read_surface_blocks(str(TREE/'GRIM_Backend/po/example/rocket.exo')); t = t*.0254
def sub(t): a, b, c_ = t.transpose(1, 0, 2); d, e, f = (a+b)/2, (b+c_)/2, (c_+a)/2; return np.vstack([np.stack(p, axis=1) for p in [(a, d, f), (b, e, d), (c_, f, e), (d, e, f)]])
keep = {k: getattr(m, k) for k in ('_TUBES_ACROSS', '_MAX_TUBES', '_MAX_BEND', '_MAX_FAN', '_HALVINGS')}
def calc(t, **change):
    for k, v in {**keep, **change}.items(): setattr(m, k, v)
    s = time.time(); L, B = radar_frame_basis(az, el, 90); body = m.MeshBody(m.MeshShape(m.to_axis_frame(t)), bounces=None); x = body.fields(L, [ghz], workers=1)[:, 0]
    J = x[:, [0, 2, 2, 1]].reshape(len(L), 2, 2); f = np.einsum('nai,nab,nbj->nij', B, J, B).reshape(len(az), 4)[:, [0, 3]]
    return 10*np.log10(4*np.pi*abs(f)**2+1e-30), len(body._bounces.corners) if hasattr(body._bounces, 'corners') else 0, time.time()-s
cases = [('as in GRIM', {}), ('tubes 2x finer', dict(_TUBES_ACROSS=80, _MAX_TUBES=10**6)), ('tubes 4x finer', dict(_TUBES_ACROSS=160, _MAX_TUBES=10**6)), ('half the bend', dict(_MAX_BEND=1., _MAX_FAN=.25, _HALVINGS=5)), ('both, 4x and half', dict(_TUBES_ACROSS=160, _MAX_TUBES=10**6, _MAX_BEND=1., _MAX_FAN=.25, _HALVINGS=5))]
got = {(mesh, name): calc(tri, **change) for mesh, tri in (('as drawn', t), ('cut in four', sub(t))) for name, change in cases}
best = got['as drawn', 'both, 4x and half'][0]; below = best.max(0)-best
for key, (levels, count, seconds) in got.items():
    off = abs(levels-best); row = []
    for lo, hi in ((0, 30), (30, 40), (40, 50)):
        some = (below >= lo) & (below < hi); row.append(f'{lo}-{hi} dB: {int(some.sum()):3d} looks, median {np.median(off[some]):4.2f}, over 1 dB {100*np.mean(off[some] > 1):3.0f}%, over 3 dB {100*np.mean(off[some] > 3):3.0f}%, most {off[some].max():4.1f}')
    print(f'{ghz:g} GHz el {el[0]:g} {key[0]:12s} {key[1]:18s} {count:6d} tubes {seconds:5.1f} s | '+' | '.join(row), flush=True)
