"""One timed compressed solve of a stock benchmark case in a fresh process, with what the stock report omits.
usage: bq.py GHOST_ROOT OUT.json CASE [threads=1 degree=1 save=fields.npz env=NAME:VAL;...]
Uses scripts/benchmark_twod_asymmetric.run unchanged. Adds: CPU seconds, peak RSS (VmHWM), field digest, inverse evidence (ranks, bytes, accounting)."""
import hashlib, json, os, resource, sys, time
import numpy as np
root, out, case = sys.argv[1:4]; kw = dict(a.split('=', 1) for a in sys.argv[4:])
for item in filter(None, kw.get('env', '').split(';')): os.environ[item.split(':', 1)[0]] = item.split(':', 1)[1]
os.chdir(root); sys.path.insert(0, root)
from scripts import benchmark_twod_asymmetric as b
keep = {}
_solve = b.solve_monostatic_rcs_2d
def solve(*a, **k):
    r = _solve(*a, **k); keep['meta'] = r['metadata']; return r
b.solve_monostatic_rcs_2d = solve
t0 = time.perf_counter()
try:
    report, fields = b.run(case, 'compressed', int(kw.get('threads', 1)), int(kw.get('degree', 1))); err = None
except Exception as exc:
    report, fields, err = {}, None, '%s: %s' % (type(exc).__name__, str(exc)[:300])
m = keep.get('meta') or {}; cf = m.get('compressed_factors') or []
def hwm():
    for line in open('/proc/self/status'):
        if line.startswith('VmHWM'): return int(line.split()[1])/1024
ru = resource.getrusage(resource.RUSAGE_SELF)
pre = [p for f in cf for p in (f.get('preconditioners') or [])]
rep = dict(case=case, kw=kw, error=err, wall=time.perf_counter()-t0, seconds=report.get('seconds'), cpu_seconds=ru.ru_utime+ru.ru_stime, peak_mib=hwm(), dofs=report.get('dofs'), backend=report.get('backend'),
           stages=report.get('stages'), residual=report.get('residual'), condition=report.get('condition'), field_sha=None if fields is None else hashlib.sha256(fields.tobytes()).hexdigest(),
           operator_bytes=report.get('operator_bytes_sum'), inverse_bytes=[p.get('bytes') for p in pre], inverse_rank=[p.get('max_rank') for p in pre], range_blocks=[p.get('range_blocks') for p in pre],
           direct_qr_blocks=[p.get('direct_qr_blocks') for p in pre], dense_fallbacks=[p.get('dense_fallbacks') for p in pre], construction=[p.get('construction') for p in pre],
           factorizations=[f.get('factorizations') for f in cf], operators=[(f.get('compressed') or {}).get('operator') for f in cf], fallback=[(f.get('compressed') or {}).get('hmatrix_fallback') for f in cf],
           sampling=report.get('sampling'), sampled_backward_error=report.get('sampled_backward_error'), tolerance=[f.get('initial_preconditioner_tolerance') for f in cf])
if fields is not None and 'save' in kw: np.savez(kw['save'], fields=fields)
json.dump(rep, open(out, 'w'), indent=1); print(json.dumps({k: v for k, v in rep.items() if k not in ('stages', 'construction', 'sampling')}))
