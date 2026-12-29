"""Linux. Fresh processes. Omit arguments for both sizes and configurations."""
import os
import sys
import subprocess
import time
import resource
import hashlib
if len(sys.argv) == 1:
    for size in ('small', 'large'):
        for run in range(3):
            for workers in ('-1', '1'):
                subprocess.run([sys.executable, __file__, size], check=True,
                               env=dict(os.environ, GRIM_FFT_WORKERS=workers, OPENBLAS_NUM_THREADS='1'))
    sys.exit()
from setup_grid import grid, np, ar, im, request

n, m = (721, 401) if sys.argv[1] == 'small' else (7200, 2000)
a = np.arange(n)*360/n
f = np.linspace(9e9, 11e9, m)
z = np.empty((n, m), complex)
for i in range(0, n, 64):
    z[i:i+64] = np.exp(1j*np.cos(np.radians(a[i:i+64, None]))*f*1.e-8)
    z[i, m//2] = np.nan
d = grid(a, f, z)
del z
q = request(d)
t = time.perf_counter()
r = ar.prepare_azimuth_range(q).items[0]
dt = time.perf_counter()-t
rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
h = hashlib.sha256()
for name in ('display', 'range_axis', 'x_edges', 'y_edges', 'az_values', 'range_scalloping_loss_db'):
    h.update(np.asarray(r[name]))
print((n,m), 'workers', im._FFT_WORKERS, 'cpus', os.cpu_count(), 'seconds', round(dt,5),
      'process peak MiB', round(rss,1), h.hexdigest(), flush=True)
