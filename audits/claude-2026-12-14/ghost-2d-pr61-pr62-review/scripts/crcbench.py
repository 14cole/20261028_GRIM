"""Cost of integrity scans on a real tiled operator: serial CRC32, threaded CRC32, SHA-256; no product code changed.
usage: crcbench.py GHOST_ROOT GEO FREQ OUT [ppw=..]   (GHOST_HMATRIX_MIN_UNKNOWNS=0 is set here)"""
import json, os, sys, time, zlib, hashlib, threading, resource, warnings
import numpy as np
from concurrent.futures import ThreadPoolExecutor
root, geo, freq, out = sys.argv[1:5]; kw = dict(a.split('=', 1) for a in sys.argv[5:])
os.environ['GHOST_HMATRIX_MIN_UNKNOWNS'] = '0'; os.environ['GHOST_2D_MIRROR_LU'] = '0'; sys.path.insert(0, root)
import ghost_backend.compressed.operator as cop, ghost_backend.compressed.factor as cfac
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
rep = dict(geo=os.path.basename(geo), freq=freq, kw=kw, scans=[]); done = set()
def med(f, n=7):
    t = []
    for _ in range(n): s = time.perf_counter(); f(); t.append(time.perf_counter() - s)
    return float(np.median(t))
_vr = cfac.CompressedFactor.verify_release
def verify_release(self):
    a = self.a
    if isinstance(a, cop.StreamedOperator) and id(a) not in done and getattr(a, '_tile_checksums', None) is not None and all(v is not None for v in a.tiles.values()):
        done.add(id(a))
        arrays = [x for key, t in a.tiles.items() for x in t if x is not None]; nbytes = sum(x.nbytes for x in arrays)
        r = dict(n=int(a.n), tiles=len(a.tiles), arrays=len(arrays), mib=nbytes/2**20, contiguous=int(sum(x.flags.c_contiguous for x in arrays)))
        rss0 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        r['product_scan_s'] = med(lambda: a.verify_integrity('before solution release'))
        items = list(a.tiles.items())
        def one(item):
            (i, j), payload = item
            return cop._tile_crc(i, j, payload)
        def par(w):
            with ThreadPoolExecutor(w) as ex: return list(ex.map(one, items))
        ref = [one(it) for it in items]
        for w in (1, 2, 4):
            assert par(w) == ref
            r[f'threads{w}_s'] = med(lambda: par(w))
        r['rss_growth_kib_during_scans'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - rss0
        r['sha256_s'] = med(lambda: [hashlib.sha256(x if x.flags.c_contiguous else np.ascontiguousarray(x)).digest() for x in arrays], 3)
        r['sha256_tobytes_s'] = med(lambda: [hashlib.sha256(x.tobytes()).digest() for x in arrays], 3)
        r['crc32_raw_s'] = med(lambda: [zlib.crc32(x if x.flags.c_contiguous else np.ascontiguousarray(x)) for x in arrays])
        r['matvec_s'] = med(lambda: a.matmul(np.ones((a.n, 1), complex)), 3)
        rep['scans'].append(r)
    return _vr(self)
cfac.CompressedFactor.verify_release = verify_release
snapshot, directory = load_geometry_snapshot(geo, {})
if 'ppw' in kw: snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=float(kw['ppw'])))
options = dict(basis_order=1, mesh_strategy='global', factorization='compressed', assembly_threads=1, blas_threads=1, angle_batch_size=48, rhs_compression='auto', dense_residual_storage='memory')
t0 = time.perf_counter()
with warnings.catch_warnings():
    warnings.simplefilter('ignore')
    with execution_scope(options, limit_blas=True), compact_samples():
        r = solve_monostatic_rcs_2d(snapshot, [float(freq)], np.arange(0., 360., 5.).tolist(), material_base_dir=directory, geometry_units='meters', compute_condition_number=True, strict_quality_gate=False)
rep['seconds_including_benchmarks'] = time.perf_counter() - t0; rep['dofs'] = r['metadata'].get('dense_largest_system'); rep['stages'] = (r['metadata'].get('runtime_profile') or {}).get('stage_seconds')
json.dump(rep, open(out, 'w'), indent=1); print(json.dumps(rep, indent=1))
