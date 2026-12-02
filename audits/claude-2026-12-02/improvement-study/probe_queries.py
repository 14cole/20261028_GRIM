"""Hierarchical Compressed build: how many native far calls, how many pairs each, native seconds vs assembler seconds.  python probe_queries.py <root> <geo> <GHz>"""
import sys, time
from pathlib import Path
root, geo, f = sys.argv[1], sys.argv[2], float(sys.argv[3]); sys.path.insert(0, str(Path(root).resolve() / "tools" / "GHOST"))
import numpy as np
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options as opt
from ghost_backend.execution.options import cpu_allocation_scope, execution_scope
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey as solve
from ghost_backend.twod.assembly.native import far as farmod
import ghost_backend.twod.operators as ops
orig = farmod.far_block; native = []; outer = []
def wrapped(*a):
    t = time.perf_counter(); r = orig(*a); native.append((time.perf_counter() - t, int(np.count_nonzero(a[8])), np.asarray(a[8]).size)); return r
farmod.far_block = wrapped
am = ops._assemble_linear_operator_matrices_multi
def wam(*a, **k):
    t = time.perf_counter(); r = am(*a, **k); outer.append(time.perf_counter() - t); return r
ops._assemble_linear_operator_matrices_multi = wam
import importlib, pkgutil, ghost_backend
for m in list(sys.modules.values()):
    if m is not None and getattr(m, "__name__", "").startswith("ghost_backend"):
        for name, v in list(vars(m).items()):
            if v is am: setattr(m, name, wam)
snap = build_geometry_snapshot(*parse_geometry(Path(geo).read_text()))
o = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization="compressed", mesh_strategy="global", basis_order=1, mesh_grading=False))
t = time.perf_counter()
with cpu_allocation_scope(1), execution_scope(o, limit_blas=True), linear_precision("double"), compact_samples():   # one CPU: clean per-call timing
    res = solve(geometry_snapshot=snap, frequencies_ghz=[f], elevations_deg=[float(x) for x in np.arange(0, 360, 2.0)], geometry_units="meters")
w = time.perf_counter() - t; n = np.array(native); st = res["metadata"]["runtime_profile"]["stage_seconds"]
print(f"wall {w:.1f} s on one CPU; stages {dict((k, round(v, 1)) for k, v in st.items())}")
print(f"assembler calls {len(outer)}, {sum(outer):.1f} s inside the assembler ({np.mean(outer) * 1e3:.2f} ms per call)")
print(f"native far calls {len(n)}, {n[:, 0].sum():.1f} s inside the native kernel; far pairs per call: median {np.median(n[:, 1]):.0f}, mean {n[:, 1].mean():.0f}, total {n[:, 1].sum():.3g}; tile entries passed total {n[:, 2].sum():.3g}")
print(f"assembler seconds outside the native kernel: {sum(outer) - n[:, 0].sum():.1f} ({(sum(outer) - n[:, 0].sum()) / len(outer) * 1e3:.2f} ms per assembler call)")
