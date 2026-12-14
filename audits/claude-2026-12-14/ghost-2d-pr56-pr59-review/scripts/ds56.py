"""Property test of PR 56 _density_sample plus a live probe on one assembly. usage: ds56.py ROOT GEO FREQ [degree]"""
import sys, os, json, time, tracemalloc
import numpy as np
root, geo, freq = sys.argv[1:4]; degree = int(sys.argv[4]) if len(sys.argv) > 4 else 1
os.environ['GHOST_HMATRIX_EXPERIMENT'] = 'weighted'; os.environ['GHOST_2D_MIRROR_LU'] = '0'
sys.path.insert(0, root)
import ghost_backend.compressed.hmatrix as hm
rng = np.random.default_rng(1); bad = []; trials = 0; split_hist = []
for trial in range(4000):
    sites = int(rng.integers(1, 400)); mult = rng.choice([1, 2, 2, 2, 3, 4], sites)
    pts = rng.normal(size=(sites, 2)); xy = np.repeat(pts, mult, axis=0)
    if rng.random() < .5: xy = xy[rng.permutation(len(xy))]          # co-located columns not adjacent in tree order
    n = len(xy); order = rng.permutation(n); coords = np.empty_like(xy); coords[order] = xy
    columns = np.arange(n); count = int(rng.integers(0, n + 3))
    out = hm._density_sample(coords, order, columns, count); trials += 1
    want = min(max(count, 0), n) if count > 0 else len(hm._spread(count, n))
    ok = len(out) == len(np.unique(out)) and (len(out) == 0 or (out.min() >= 0 and out.max() < n)) and np.all(np.diff(out) > 0)
    if count > 0 and count < n and len(out) != count: ok = False
    if not ok: bad.append((sites, n, count, len(out)))
    if 0 < count < n:
        _, inv = np.unique(xy, axis=0, return_inverse=True); inv = inv.ravel(); chosen = np.zeros(n, bool); chosen[out] = True
        groups = np.bincount(inv); hit = np.bincount(inv, weights=chosen); split_hist.append(float(np.mean((hit > 0) & (hit < groups) & (groups > 1))))
print(json.dumps(dict(trials=trials, violations=len(bad), examples=bad[:5], mean_fraction_of_multi_sites_split=float(np.mean(split_hist)))))
# live probe
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
orig = hm._density_sample; stats = dict(calls=0, seconds=0., size=0, count=0, groups=0, exact_pairs=0, split=0, picked_sites=0, max_size=0, peak_tracemalloc=0, plain_sites=0)
def probe(coordinates, order, columns, count):
    t = time.perf_counter(); out = orig(coordinates, order, columns, count); stats['seconds'] += time.perf_counter() - t
    xy = coordinates[order[columns]]; _, inv = np.unique(xy, axis=0, return_inverse=True); inv = inv.ravel(); g = np.bincount(inv)
    chosen = np.zeros(len(columns), bool); chosen[out] = True; hit = np.bincount(inv, weights=chosen)
    plain = np.zeros(len(columns), bool); plain[hm._spread(count, len(columns))] = True
    stats['calls'] += 1; stats['size'] += len(columns); stats['count'] += len(out); stats['groups'] += len(g); stats['exact_pairs'] += int((g > 1).sum())
    stats['split'] += int(((hit > 0) & (hit < g)).sum()); stats['picked_sites'] += int((hit > 0).sum()); stats['plain_sites'] += int((np.bincount(inv, weights=plain) > 0).sum()); stats['max_size'] = max(stats['max_size'], len(columns))
    return out
hm._density_sample = probe
snapshot, directory = load_geometry_snapshot(geo, {})
options = dict(basis_order=degree, mesh_strategy='global', factorization='compressed', assembly_threads=1, blas_threads=1, angle_batch_size=48, rhs_compression='auto', dense_residual_storage='memory')
with execution_scope(options, limit_blas=True), compact_samples():
    r = solve_monostatic_rcs_2d(snapshot, [float(freq)], np.arange(0., 360., 30.).tolist(), material_base_dir=directory, geometry_units='meters', compute_condition_number=True)
stats['dofs'] = r['metadata'].get('dense_largest_system'); print(json.dumps(stats))
