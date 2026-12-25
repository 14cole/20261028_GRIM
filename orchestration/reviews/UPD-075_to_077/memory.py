"""UPD-076: does Align with Interpolate stay below the memory that the window asks for first, now that it may add a look and leave out channels?

    memory.py CHECKOUT
"""
import sys
import tracemalloc
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid

warnings.simplefilter('ignore')
U, rng, over = dict(azimuth='deg', elevation='deg', frequency='GHz'), np.random.default_rng(1), 0
for storage in ('single', 'double', 'power and phase'):
    for own, ref, channels, what in ((np.arange(0, 360, .5), np.arange(-180, 180, .5) + .2, ['VV', 'HH', 'VH', 'HV'], 'a turn, across the seam'),
                                     (np.arange(0, 360, .5), np.arange(-180, 180, .5) + .2, ['HV', 'HH', 'VV'], 'across the seam, one channel less, another order'),
                                     (np.arange(0, 180.1, .5), np.arange(10, 170, .5) + .2, ['VV', 'HH', 'VH', 'HV'], 'a sector, as before')):
        shape = (len(own), 1, 400, 4)
        field = rng.normal(size=shape) + 1j * rng.normal(size=shape)
        samples = dict(rcs_power=np.abs(field) ** 2, rcs_phase=np.angle(field)) if storage[0] == 'p' else dict(rcs=field.astype(np.complex64 if storage == 'single' else complex))
        file = RcsGrid(own, [0.], np.linspace(8, 12, 400), ['VV', 'HH', 'VH', 'HV'], units=U, **samples)
        small = (len(ref), 1, 400, len(channels))
        reference = RcsGrid(ref, [0.], np.linspace(8, 12, 400), channels, units=U, rcs=np.ones(small, np.complex64))
        asked = file._alignment_interpolation_peak_bytes(reference)
        tracemalloc.start(); result = file.align_to(reference, mode='interp'); peak = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
        over += peak > asked
        print(f'{storage:16s} {what:50s} asked for {asked / 2**20:6.0f} MiB, used {peak / 2**20:6.0f} MiB' + ('  MORE' if peak > asked else ''))
sys.exit(bool(over))
