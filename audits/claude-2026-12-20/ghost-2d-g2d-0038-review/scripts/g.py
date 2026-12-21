"""My driver for the unmodified product (dense solve). Geometry from my own analytic curves (mfs.curve).
usage: g.py TREE MYSRC OUT.npy JSON   JSON keys: family n p variant(sample|mean|fixed|inner|outer) eps mu(list of 3 complex as [re,im]) f form(base|core|shell|both)"""
import sys, json, time, resource, hashlib
import numpy as np
tree, mysrc, out, cfg = sys.argv[1], sys.argv[2], sys.argv[3], json.loads(sys.argv[4])
sys.path.insert(0, tree); sys.path.insert(0, mysrc)
import mfs
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.twod.formulations import combined_regions as cr
fam, n, p = cfg['family'], cfg['n'], cfg.get('p', 1); variant = cfg.get('variant', 'sample'); form = cfg.get('form', 'base')
def pts(i, m):
    t = -2*np.pi*np.arange(m)/m
    if cfg.get('warp'): t = t-float(cfg['warp'])*np.sin(t+.7)              # nonuniform samples of the same curve
    return mfs.curve(fam, i, t)[0]
def comp(z):                                                              # my own statement of the chord-mean offset
    u = (2*z-np.roll(z, 1)-np.roll(z, -1))/12; t = np.roll(z, -1)-np.roll(z, 1); nrm = 1j*t/abs(t)
    return z+nrm*(u.real*nrm.real+u.imag*nrm.imag)
def sub(i):
    old = pts(i, n//2); o = np.empty(n, complex); o[::2] = old; o[1::2] = (old+np.roll(old, -1))/2; return o
zz = {'sample': lambda: [pts(0, n), pts(1, n)], 'mean': lambda: [comp(pts(0, n)), comp(pts(1, n))], 'fixed': lambda: [sub(0), sub(1)],
      'inner': lambda: [sub(0), pts(1, n)], 'outer': lambda: [pts(0, n), sub(1)], 'innermean': lambda: [pts(0, n), comp(pts(1, n))]}[variant]()
if 'eps' in cfg: eps = [complex(*v) for v in cfg['eps']]; mu = [complex(*v) for v in cfg['mu']]
else: eps, mu = mfs.materials(fam, cfg.get('core', 400.), cfg.get('loss', 0.))
lines = ['Title: review']
for i, (flag, z) in enumerate(zip(['3 1 0 1 0', '5 1 0 1 2'], zz)):
    lines += ['Segment: loop'+str(i), 'properties: '+flag]
    lines += [' '.join('%.16g' % v for v in (a.real, a.imag, b.real, b.imag)) for a, b in zip(z, np.roll(z, -1))]
lines += ['', 'IBCS_Resistances:', '', 'Dielectrics:']
for k in (1, 2): lines.append(' '.join('%.16g' % v for v in (k, eps[k].real, eps[k].imag, mu[k].real, mu[k].imag)))
src = '\n'.join(lines+[''])
shape = build_geometry_snapshot(*parse_geometry(src))
changed = []; gam = {}
orig = cr.couplings
def alter(mesh, layout):
    fresh = 'combined_couplings' not in layout; o = orig(mesh, layout)
    if fresh:
        for key in o:
            if (form in ('core', 'both') and key[1] == 2) or (form in ('shell', 'both') and key[1] == 1): o[key] *= -1
            gam[str((layout['polarization'],)+tuple(int(v) for v in key))] = [complex(o[key]).real, complex(o[key]).imag, complex(layout['region_props'][key[1]]['k']).real, complex(layout['region_props'][key[1]]['k']).imag]
        changed.append(layout['polarization'])
    return o
for name, mod in list(sys.modules.items()):
    if name.startswith('ghost_backend'):
        for k, v in list(vars(mod).items()):
            if v is orig: setattr(mod, k, alter)
if cfg.get('seed'):
    from ghost_backend.compressed import hmatrix as hm
    from types import SimpleNamespace
    hm.secrets = SimpleNamespace(randbits=lambda bits: 8619); oi = hm.HMatrixOperator.__init__
    def init(self, *a, **k): k['seed'] = cfg['seed']; oi(self, *a, **k)
    hm.HMatrixOperator.__init__ = init
opts = dict(automatic_options(8.), assembly_threads=1, blas_threads=1, basis_order=p, mesh_strategy='global', factorization=cfg.get('fit', 'dense'),
            angle_batch_size=256, rhs_compression='off' if cfg.get('fit', 'dense') == 'dense' else 'auto', dense_residual_storage='auto')
t = time.perf_counter()
with execution_scope(opts, limit_blas=True), compact_samples():
    res = solve_monostatic_rcs_2d(shape, [cfg['f']], list(range(361)), geometry_units='meters', strict_quality_gate=False, compute_condition_number=True)
wall = time.perf_counter()-t; m = res['metadata']
F = np.array([complex(v['rcs_amp_real'], v['rcs_amp_imag']) for v in res['samples']]).reshape(361, 2)
np.save(out, F)
print(json.dumps(dict(cfg=cfg, wall=wall, rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024, unknowns=m['dense_largest_system'], condition=m['condition_est_max'],
                      gate=bool(m['quality_gate']['passed']), backend=m['linear_backend'], digest=hashlib.sha256(F.tobytes()).hexdigest(), geom=hashlib.sha256(src.encode()).hexdigest(), gamma=gam)))
