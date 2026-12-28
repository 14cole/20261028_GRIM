"""Time and memory of one ISAR image of a large sweep (UPD-179).

    python large.py CHECKOUT looks frequencies span method mode [keep]

With "keep" the complex image is kept as well, as the window does for a coherent image. The peak of the memory is
measured while the image is formed, and set beside what GRIM reckons with before it starts.
"""
import os
import resource
import sys
import time

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(name, '1')
sys.path.insert(0, sys.argv[1])
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.scripting import api

looks, count, span, method, mode = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), sys.argv[5], sys.argv[6]
az = np.linspace(-span / 2, span / 2, looks) if span < 360 else np.arange(looks) * 360. / looks
f = np.linspace(8, 12, count)
k = 4 * np.pi * f * 1e9 / 299_792_458.
a = np.radians(az)[:, None]
s = np.zeros((looks, count), complex)
for x, y, size in ((0, 0, 1), (.3, .5, .5)):
    s += size * np.exp(-1j * k * (x * np.sin(a) + y * np.cos(a)))
grid = RcsGrid(az, [0.], f, ['VV'], rcs=s[:, None, :, None].astype(np.complex64), units=dict(azimuth='deg', elevation='deg', frequency='GHz'))
del s
before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024**2
start = time.perf_counter()
options = {} if method == 'default' else dict(reconstruction=method)
if sys.argv[7:] == ['keep']:
    options['retain_complex'] = True
try:
    images, _ = api.form_isar(grid, aperture_mode=mode, **options)
    level = np.asarray(images[0]['magnitude'])
    x, y = np.asarray(images[0]['x_range']), np.asarray(images[0]['y_range'])
    near = level[np.argmin(abs(x - .3)) - 3:np.argmin(abs(x - .3)) + 4, np.argmin(abs(y - .5)) - 3:np.argmin(abs(y - .5)) + 4].max() / .5
    used = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024**2 - before
    text = f'{level.shape[0]} x {level.shape[1]} pixels, target at (0.3, 0.5) m {20 * np.log10(near):.2f} dB, {used * 1024**3 / level.size:.0f} bytes a pixel'
    try:
        from GRIM_Backend.isar.backprojection import working_set_bytes
        text += f', reckoned {working_set_bytes((x, y), count) / 1024**3:.2f} GB'
    except Exception as error:
        text += f' ({type(error).__name__}: {error})'
except Exception as error:
    text = f'{type(error).__name__}: {error}'
print(f'{os.path.basename(sys.argv[1])} {looks} x {count}, {span:g} deg, {method}, {mode}: {time.perf_counter() - start:.1f} s, at most '
      f'{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024**2:.2f} GB ({before:.2f} before), {text}', flush=True)
