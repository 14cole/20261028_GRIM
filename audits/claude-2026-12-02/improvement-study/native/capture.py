"""Capture the arguments of real far_block calls during a Dense solve.  python capture.py <root> <geo> <GHz> <out.npz>
Keeps the call with the most far pairs, plus call counts and quadrature sizes over the whole solve."""
import sys, collections
from pathlib import Path
root, geo, f, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]; sys.path.insert(0, str(Path(root).resolve() / "tools" / "GHOST"))
import numpy as np
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options as opt
from ghost_backend.execution.options import cpu_allocation_scope, execution_scope
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey as solve
from ghost_backend.twod.assembly.native import far as farmod
import ghost_backend.twod.operators as ops
orig = farmod.far_block; best = [0, None]; stats = collections.Counter()
def wrapped(table, k, obs_pts, src_pts, weights, phi, obs_normals, src_normals, far, obs_normal_deriv, want_s, want_k, mirrored):
    n = int(np.count_nonzero(far)); q = len(weights); stats[(q, np.asarray(phi).shape[1], bool(want_s), bool(want_k), bool(mirrored), table.normalized_power.shape[1] - 1, len(table.bounds) - 1)] += n
    if n > best[0]:
        best[0] = n; best[1] = dict(k=complex(k), obs_pts=np.array(obs_pts), src_pts=np.array(src_pts), weights=np.array(weights), phi=np.array(phi), obs_normals=np.array(obs_normals), src_normals=np.array(src_normals),
                                    far=np.array(far, np.uint8), flags=np.array([obs_normal_deriv, want_s, want_k, mirrored], int), bounds=np.array(table.bounds), coeff=np.array(table.normalized_power))
    return orig(table, k, obs_pts, src_pts, weights, phi, obs_normals, src_normals, far, obs_normal_deriv, want_s, want_k, mirrored)
farmod.far_block = wrapped
for name in dir(ops):
    if getattr(ops, name) is orig: setattr(ops, name, wrapped)
snap = build_geometry_snapshot(*parse_geometry(Path(geo).read_text()))
o = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization="dense", mesh_strategy="global", basis_order=int(sys.argv[5]) if len(sys.argv) > 5 else 1, mesh_grading=False))
with cpu_allocation_scope(1), execution_scope(o, limit_blas=True), linear_precision("double"), compact_samples():
    solve(geometry_snapshot=snap, frequencies_ghz=[f], elevations_deg=[0.0, 90.0], geometry_units="meters")
np.savez(out, **best[1]); print("far pairs in kept call", best[0])
for key, n in stats.most_common(): print("  (q, width, S, K, mirrored, table degree, intervals)", key, "far pairs", n)
