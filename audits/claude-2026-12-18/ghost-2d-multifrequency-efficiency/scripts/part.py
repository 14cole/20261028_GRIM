"""Hierarchical backend on ONE shared mesh at several frequencies (research timers, in-memory wrappers only):
 time of the frequency-independent parts (cluster tree, block partition) against the whole solve,
 block list identity between frequencies, per-block ranks at each frequency, and how many sampled entries
 a perfect rank forecast from another frequency could save.
usage: part.py GHOST_ROOT GEO FREQS UNITS OUT.json [ppw=N] [nang=9]"""
import json, os, sys, time, hashlib
import numpy as np
root, geo, freqs, units, out = sys.argv[1:6]; kw = dict(a.split('=', 1) for a in sys.argv[6:])
os.environ['GHOST_2D_MIRROR_LU'] = '0'; sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.compressed import hmatrix as hm
snapshot, directory = load_geometry_snapshot(geo, {})
if 'ppw' in kw:
    from ghost_backend.runs.controls import specified_mesh_snapshot
    snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
fr = [float(x) for x in freqs.split(',')]; ang = np.linspace(0., 360., int(kw.get('nang', 9)), endpoint=False).tolist()
options = dict(factorization='compressed', basis_order=1, mesh_strategy='global', assembly_threads=1, blas_threads=1, angle_batch_size=256)
T = dict(tree=0., partition=0., cross=0.); blocks = []; parts = []; cur = {}
o_init, o_part, o_cross = hm.ClusterTree.__init__, hm.ClusterTree.partition, hm.cross_approximation
def w_init(self, *a, **k):
    t = time.perf_counter(); o_init(self, *a, **k); T['tree'] += time.perf_counter()-t
def w_part(self, eta):
    t = time.perf_counter(); r = o_part(self, eta); T['partition'] += time.perf_counter()-t
    far, near = r[0], r[1]; sig = hashlib.sha256(repr((sorted((k, tuple(map(int, np.ravel(v)))) for k, v in far.items()), sorted((k, tuple(map(int, np.ravel(v)))) for k, v in near.items()))).encode()).hexdigest()[:16]
    parts.append(dict(n=int(len(self.order)), far=int(sum(len(v) for v in far.values())), near=int(sum(len(v) for v in near.values())), signature=sig)); return r
def w_cross(rows, columns, shape, tolerance, start_rank, rng, max_rank=None, **k):
    m, n = shape; c = dict(rows=0, cols=0)
    def rw(I):
        c['rows'] += len(np.atleast_1d(I)); return rows(I)
    def cw(J):
        c['cols'] += len(np.atleast_1d(J)); return columns(J)
    if k.get('submatrix') is not None:
        sub = k['submatrix']
        def sw(I, J):
            c['cols'] += len(np.atleast_1d(J)); return sub(I, J)
        k = dict(k, submatrix=sw)
    t = time.perf_counter(); res = o_cross(rw, cw, shape, tolerance, start_rank, rng, max_rank, **k); dt = time.perf_counter()-t; T['cross'] += dt
    blocks.append(dict(m=int(m), n=int(n), start=int(start_rank), ranks=[int(u.shape[1]) for u, v in res[0]], rows=c['rows'], cols=c['cols'], seconds=dt)); return res
hm.ClusterTree.__init__, hm.ClusterTree.partition, hm.cross_approximation = w_init, w_part, w_cross
rep = dict(geo=os.path.basename(geo), freqs=fr, kw=kw, runs=[])
for f in fr:
    for k in T: T[k] = 0.
    blocks.clear(); parts.clear(); t = time.perf_counter()
    with execution_scope(options, limit_blas=True), compact_samples():
        r = solve_monostatic_rcs_2d(snapshot, [f], ang, material_base_dir=directory, geometry_units=units, strict_quality_gate=False, mesh_reference_ghz=max(fr))
    md = r['metadata']; run = dict(frequency=f, seconds=time.perf_counter()-t, timers=dict(T), partitions=list(parts), backend=md.get('linear_backend'), dofs=md.get('dense_largest_system'), stages=(md.get('runtime_profile') or {}).get('stage_seconds'),
               blocks=[dict(b) for b in blocks])
    ev = sum(b['rows']*b['n']+b['cols']*b['m'] for b in blocks); need = sum((max(b['ranks'])+8)*b['n']+max(b['ranks'])*b['m'] for b in blocks if b['ranks'])
    run.update(sampled_entries=int(ev), entries_with_known_rank=int(need)); rep['runs'].append(run)
    print(f, 'dofs', run['dofs'], run['backend'], '%.1fs' % run['seconds'], {k: round(v, 3) for k, v in T.items()}, 'far-blocks', len(blocks), 'partition calls', len(parts), 'sampled entries %.3g, with known rank %.3g (%.0f%%)' % (ev, need, 100.*need/max(ev, 1)), flush=True)
a = rep['runs']
for i in range(1, len(a)):
    p, q = a[0]['blocks'], a[i]['blocks']; same = len(p) == len(q) and all(x['m'] == y['m'] and x['n'] == y['n'] for x, y in zip(p, q))
    line = dict(pair=[a[0]['frequency'], a[i]['frequency']], same_block_list=bool(same), same_partition_signature=[x['signature'] for x in a[0]['partitions']] == [x['signature'] for x in a[i]['partitions']])
    if same:
        r0 = np.array([max(x['ranks']) for x in p]); r1 = np.array([max(x['ranks']) for x in q])
        line.update(blocks=len(p), rank_mean=[float(r0.mean()), float(r1.mean())], rank_max=[int(r0.max()), int(r1.max())], equal=float(np.mean(r0 == r1)), within_2=float(np.mean(abs(r0-r1) <= 2)), underforecast_more_than_2=float(np.mean(r1 > r0+2)), correlation=float(np.corrcoef(r0, r1)[0, 1]))
    rep.setdefault('pairs', []).append(line); print(json.dumps(line), flush=True)
for r in rep['runs']: r['blocks'] = r['blocks'][:2000]
json.dump(rep, open(out, 'w'), indent=1)
