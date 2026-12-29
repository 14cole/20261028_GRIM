import sys
import numpy as np
from GRIM_Backend.isar.geometry import angular_bands
rng = np.random.default_rng(1)
for n in (201, 1001):
    for j in (.1, .15, .2, .25, .3, .35, .4):
        c = []
        for _ in range(400):
            a = .1*(np.arange(n) + rng.uniform(-j, j, n)); c.append(len(angular_bands(range(n), a)))
        c = np.array(c); print(f'{n} looks, jitter ±{j:.2f} step: split into more than one image in {np.mean(c > 1)*100:.0f} % of 400 sweeps, up to {c.max()} images')
    for j in (.05, .1, .15, .2):
        c = np.array([len(angular_bands(range(n), .1*(np.arange(n) + rng.normal(0, j, n)))) for _ in range(400)]); print(f'{n} looks, normal jitter {j:.2f} step rms: split in {np.mean(c > 1)*100:.0f} %')
# two passes of the same step, offset by a part of the step
for off in (.02, .1, .2, .25, .28, .29, .3, .4):
    b = np.arange(0, 20.001, .5); a = np.sort(np.r_[b, b + off*.5]); print('offset', off, 'of the step:', len(angular_bands(range(len(a)), a)), 'images')
# three passes
b = np.arange(0, 20.001, .5); a = np.sort(np.r_[b, b + .02, b + .04]); print('three passes', len(angular_bands(range(len(a)), a)))
# fine near nose, coarse elsewhere; every second look missing
a = np.r_[np.arange(-10, 0, .5), np.arange(0, 2, .1), np.arange(2, 10, .5)]; print('fine and coarse', len(angular_bands(range(len(a)), a)))
