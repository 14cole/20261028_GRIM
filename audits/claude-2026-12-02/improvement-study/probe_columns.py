"""Count thin-layer prepare_columns calls: how many, strip widths, repeated column sets, seconds.  python probe_columns.py <root> <geo> <GHz>"""
import sys, time, json, collections
from pathlib import Path
root, geo, f = sys.argv[1], sys.argv[2], float(sys.argv[3]); sys.path.insert(0, str(Path(root).resolve() / "tools" / "GHOST"))
import numpy as np
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options as opt
from ghost_backend.execution.options import cpu_allocation_scope, execution_scope, fresh_cpu_budget
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey as solve
from ghost_backend.compressed import coefficients as co
from ghost_backend.twod import operators as ops
cls = next(v for v in vars(co).values() if isinstance(v, type) and "prepare_columns" in vars(v))
calls = []; seen = collections.Counter(); orig = cls.prepare_columns; prim = cls._primitive; prims = []
def wrapped(self, columns):
    t = time.perf_counter(); orig(self, columns); c = np.asarray(columns); key = c.tobytes(); seen[key] += 1
    calls.append((len(c), time.perf_counter() - t, getattr(self, "n", 0), ops.get_assembly_threads()))
def wprim(self, kind, rows, cols, k, weights):
    t = time.perf_counter(); v = prim(self, kind, rows, cols, k, weights); prims.append((kind, len(rows), len(cols), time.perf_counter() - t)); return v
cls.prepare_columns = wrapped; cls._primitive = wprim
snap = build_geometry_snapshot(*parse_geometry(Path(geo).read_text()))
o = opt.validate_options(dict(opt.EFFICIENT_DEFAULTS, factorization="compressed", mesh_strategy="global", basis_order=1, mesh_grading=False))
t = time.perf_counter()
with cpu_allocation_scope(fresh_cpu_budget(interactive=True)), execution_scope(o, limit_blas=True), linear_precision("double"), compact_samples():
    solve(geometry_snapshot=snap, frequencies_ghz=[f], elevations_deg=[float(x) for x in np.arange(0, 360, 2.0)], geometry_units="meters")
w = time.perf_counter() - t; a = np.array(calls)
print(f"wall {w:.1f} s; prepare_columns calls {len(calls)}, distinct column sets {len(seen)}, most repeats {max(seen.values())}; system n {int(a[0,2])}; strip widths min/median/max {a[:,0].min():.0f}/{np.median(a[:,0]):.0f}/{a[:,0].max():.0f}; "
      f"sum of widths {a[:,0].sum():.0f}; seconds total {a[:,1].sum():.1f}; assembly threads {set(a[:,3])}")
by = collections.defaultdict(lambda: [0, 0, 0.0])
for kind, r, c, s in prims: b = by[kind]; b[0] += 1; b[1] += r * c; b[2] += s
for kind, (n, pairs, s) in by.items(): print(f"  primitive {kind}: calls {n}, node pairs {pairs:.3g}, {s:.1f} s, {s / pairs * 1e6:.2f} us per node pair")
