"""Stock airfoil runner (run_local_monostatic_exploratory.py, unchanged settings) in a fresh process, with capture.
usage: sweep63.py GHOST_ROOT OUTDIR [smoke]     4 assembly/BLAS threads, 1-10 GHz, 361 angles, P1, 20 panels per wavelength.
Records per frequency: wall seconds, stage seconds, peak RSS so far, raw complex fields (npz + sha256), right-hand-side records;
a sampler thread records CPU seconds and RSS every 0.25 s to find intervals without solver CPU use."""
import hashlib, json, os, sys, threading, time, resource
import numpy as np
root, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); smoke = len(sys.argv) > 3
os.makedirs(out); os.environ['GHOST_2D_MIRROR_LU'] = '0'
os.chdir(os.path.join(root, 'ghost_backend')); sys.path.insert(0, root)
from ghost_backend import run_local_monostatic_exploratory as driver
from ghost_backend.compressed import hmatrix
from ghost_backend.runs import exploratory
import ghost_backend.twod.solver as solver
assert driver.FACTORIZATION == 'compressed' and driver.BASIS_ORDER == 1 and driver.PANELS_PER_WAVELENGTH == 20 and driver.ANGLE_BATCH_SIZE == 256
assert [round(float(f), 9) for f in driver.FREQUENCIES_GHZ] == list(range(1, 11)) and len(driver.AZIMUTHS_DEG) == 361 and hmatrix.EXTENDED_CLUSTER_LIMIT == 1024
driver.OUTPUT_DIR = os.path.join(out, 'fields')
if smoke: driver.FREQUENCIES_GHZ = driver.FREQUENCIES_GHZ[:1]
select = exploratory.select_exploratory_mesh
def limited(*a, **k):
    k['execution_overrides'] = dict(k['execution_overrides'], assembly_threads=4, blas_threads=4); return select(*a, **k)
exploratory.select_exploratory_mesh = limited
def hwm():
    for line in open('/proc/self/status'):
        if line.startswith('VmHWM'): return int(line.split()[1])/1024
def rss():
    for line in open('/proc/self/status'):
        if line.startswith('VmRSS'): return int(line.split()[1])/1024
rows = []; t0 = time.perf_counter(); samples = []; stop = threading.Event()
def sampler():
    while not stop.wait(.25):
        samples.append((time.perf_counter()-t0, time.process_time(), rss()))
threading.Thread(target=sampler, daemon=True).start()
_solve = solver.solve_monostatic_rcs_2d
def solve(*a, **k):
    start = time.perf_counter(); r = _solve(*a, **k); m = r['metadata']; s = r['samples']
    f = np.array([complex(x['rcs_amp_real'], x['rcs_amp_imag']) for x in s]); pol = np.array([x['polarization'] for x in s])
    ghz = float(k['frequencies_ghz'][0]); np.savez(os.path.join(out, 'f%02d.npz' % round(ghz)), fields=f, pol=pol)
    cf = m.get('compressed_factors') or []
    rows.append(dict(ghz=ghz, solve_seconds=time.perf_counter()-start, begin=start-t0, end=time.perf_counter()-t0, peak_mib=hwm(), dofs=m.get('dense_largest_system') or m.get('largest_system'),
                     stages=(m.get('runtime_profile') or {}).get('stage_seconds'),
                     sha={p: hashlib.sha256(f[pol == p].tobytes()).hexdigest() for p in sorted(set(pol.tolist()))}, samples=len(f),
                     factors=json.loads(json.dumps(cf, default=str)),
                     rhs=json.loads(json.dumps(m.get('sweep_compression'), default=str)),
                     channel_factors=json.loads(json.dumps({p: (c or {}).get('compressed_factors') for p, c in (m.get('channel_metadata') or {}).items()}, default=str))))
    json.dump(rows, open(os.path.join(out, 'rows.json'), 'w')); return r
solver.solve_monostatic_rcs_2d = solve
started = time.perf_counter(); driver.main(); wall = time.perf_counter()-started; stop.set()
ru = resource.getrusage(resource.RUSAGE_SELF)
json.dump(dict(root=root, wall_seconds=wall, peak_mib=hwm(), ru_maxrss_mib=ru.ru_maxrss/1024, cpu_user=ru.ru_utime, cpu_system=ru.ru_stime, rows=rows), open(os.path.join(out, 'run.json'), 'w'))
np.save(os.path.join(out, 'samples.npy'), np.array(samples))
print('wall', wall, 'peak', hwm())
