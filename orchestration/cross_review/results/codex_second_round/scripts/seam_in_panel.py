"""seam_in_panel.py CHECKOUT CASE GHZ [CASE GHZ ...]: a filled seam in a wide panel less the same panel without it, as line parts of Assembly use it. Automatic against two fine meshes (cubic at 1.5 times, quadratic at 2.5 times the reference density).
CASE = panel width x height @ seam's place : seam's width x depth : eps' : eps''   in mm, or a letter: A B C D E F (Codex's cases)."""
import os, sys, time, warnings; warnings.simplefilter('ignore'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
sys.path[:0] = [sys.argv[1]+'/tools/GHOST', os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../reviews/UPD-242'))]
from small_bodies import field
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.execution.options import automatic_options
from ghost_backend.runs.quality import scale_snapshot_panel_density
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified
CODEX = dict(A='620x95@27:0.5x10:3.1:-0.09', B='180x64@7:1x22:3.1:-0.09', C='620x95@27:3x14:4.5:-0.18', D='1115x152@0:0.5x1:3.1:-0.09', E='620x95@27:0.1x4:3.1:-0.09', F='210x28@98.25:1.5x3.4:4.35:-0.025')
LOOKS = [float(v) for v in range(0, 181, 5)]; OPTIONS = dict(assembly_threads=1, blas_threads=1)
def snap(parts, material=''):
    text = 'Title: panel\n'
    for i, (properties, points) in enumerate(parts): text += f'Segment: part{i} {properties.split()[0]}\nproperties: {properties}\n'+''.join('{:.15g} {:.15g} {:.15g} {:.15g}\n'.format(*p, *q) for p, q in zip(points, points[1:]))
    return build_geometry_snapshot(*parse_geometry(text+f'IBCS_Resistances:\n\nDielectrics:\n{material}\n'))
def drawn(case):
    size, seam, e1, e2 = CODEX.get(case, case).split(':'); size, x = size.split('@'); (a, h), (w, d), x = [[float(v)/1e3 for v in t.split('x')] for t in (size, seam)]+[float(x)/1e3]; t = h/2; l, r = x-w/2, x+w/2
    around = np.array([[r, t], [a/2, t], [a/2, -t], [-a/2, -t], [-a/2, t], [l, t]])
    return (snap([('2 0 0 0 0', around), ('3 0 0 1 0', np.array([[l, t], [r, t]])), ('4 0 0 1 0', np.array([[l, t], [l, t-d], [r, t-d], [r, t]]))], f'1 {e1} {e2} 1 0'), snap([('2 0 0 0 0', np.r_[around, [[r, t]]])]))
db = lambda v: 20*np.log10(np.maximum(np.abs(v), 1e-300)); told = []
def keep(r): m = r['metadata']; told.append(f"{m.get('polynomial_degree', 1)}:{m['panel_count']}/{(m.get('adaptive_mesh') or {}).get('initial_coarsening')}"); return field(r)
for case, ghz in zip(sys.argv[2::2], map(float, sys.argv[3::2])):
    there, plain = drawn(case); told.clear(); t = time.time()
    auto = [keep(solve_monostatic_rcs_2d_certified(s, [ghz], LOOKS, geometry_units='meters', execution_options=dict(automatic_options(), **OPTIONS))) for s in (there, plain)]; t = time.time()-t
    fine = lambda s, order, factor: field(solve_monostatic_rcs_2d(scale_snapshot_panel_density(s, factor), [ghz], LOOKS, geometry_units='meters', execution_options=dict(basis_order=order, mesh_strategy='global', factorization='dense', **OPTIONS)))
    ref, other = fine(there, 3, 1.5)-fine(plain, 3, 1.5), fine(there, 2, 2.5)-fine(plain, 2, 2.5); got = auto[0]-auto[1]; k = 2*np.pi*ghz*1e9/299792458.
    print(f'{case} at {ghz:g} GHz ({t:.1f} s, degree:panels/coarsening {told[0]} with, {told[1]} without):')
    for p, name in ((0, 'VV'), (1, 'HH')):
        x, e, sure = db(ref[p]), db(got[p])-db(ref[p]), abs(db(other[p])-db(ref[p])); peak = x.max(); near = x > peak-20; e, sure = e[near], sure[near]; i = np.argmax(abs(e)); level = lambda a: 20*np.log10(a)-10*np.log10(4*k)+10*np.log10(2*k/(2*np.pi))
        print(f'   {name}: peak {level(10**(peak/20)):6.1f} dBsm for 1 m, {peak-db(auto[1][p]).max():6.1f} dB against the panel; within 20 dB of it off by {np.median(abs(e)):.2f} dB (median), at most {e[i]:+.2f} dB; more than 3 dB on {(abs(e) > 3).sum()} of {len(e)} looks; fine meshes agree within {sure.max():.2f} dB', flush=True)
