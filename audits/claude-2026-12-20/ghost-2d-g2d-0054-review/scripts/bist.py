"""Bistatic reciprocity and passivity. usage: bist.py TREE MYSRC CASE ARM KERNEL_DIR OUT.npy   (ARM: base | dual | together | dense)
24 incidences and 360 observations, 15 degree and 1 degree grids, so every reciprocal partner lies on the grid."""
import sys, json, hashlib
tree, mysrc, case, arm, kdir, out = sys.argv[1:]
sys.path.insert(0, tree); sys.path.insert(0, mysrc); sys.path.insert(0, kdir)
import numpy as np
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import solve_bistatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.execution.options import automatic_options, execution_scope
import shapes57 as big
ghz, cap, deg = big.SPEC[case]; scene = build_geometry_snapshot(*parse_geometry(big.text(case)))
events = None
if arm in ('dual', 'together'):
    import candidates; candidates.install(arm); events = candidates.events
if arm == 'together':
    import radial; radial.install()
opt = dict(automatic_options(5. if arm == 'dense' else cap), assembly_threads=1, blas_threads=1, basis_order=deg, mesh_strategy='global', angle_batch_size=256)
opt.update(dict(factorization='dense', rhs_compression='off') if arm == 'dense' else dict(factorization='compressed', rhs_compression='auto'))
inc = list(range(0, 360, 15)); obs = list(range(360))
with execution_scope(opt, limit_blas=True), compact_samples():
    r = solve_bistatic_rcs_2d(scene, list(ghz), inc, obs, geometry_units='meters', strict_quality_gate=arm != 'dense')
F = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in r['samples']], dtype='<c16').reshape(len(inc), len(obs), 2)
np.save(out, F)
# Reciprocity: source at a seen from b equals source at b seen from a, with directions reversed by 180 degrees.
worst = 0.
for i, a in enumerate(inc):
    for j, b in enumerate(inc):
        x = F[i, (b+180) % 360]; y = F[j, (a+180) % 360]
        worst = max(worst, float((np.abs(x-y)/np.abs(F).max(axis=(0, 1))).max()))
# Passivity: mean scattered power over all directions against the forward amplitude (optical theorem, up to the solver's constant).
power = (np.abs(F)**2).mean(axis=1); forward = np.array([F[i, a] for i, a in enumerate(inc)])
print(json.dumps(dict(case=case, arm=arm, backend=r['metadata']['linear_backend'], n=r['metadata']['dense_largest_system'], events=events, reciprocity=worst,
                      ratio_im=[float(np.min(power/np.abs(forward.imag))), float(np.max(power/np.abs(forward.imag)))],
                      ratio_re=[float(np.min(power/np.abs(forward.real))), float(np.max(power/np.abs(forward.real)))], digest=hashlib.sha256(F.tobytes()).hexdigest())))
