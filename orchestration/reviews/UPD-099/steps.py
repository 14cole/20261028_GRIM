"""How far off is an average over azimuth when the steps are too coarse? For the table in the guide of the PO Solver tab.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-099/steps.py [BOUNCES]          (all of them take about 15 minutes, 1 takes one)

My own finned rocket, 119 in long like the guide's, at 3 GHz and level: 3,600 azimuths, then the averages that each coarser step gives, wherever its
looks fall.
"""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-093'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from rocket import rocket
from window import work
from tests.test_assembly_mesh import write_stl
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.integrations.ghost import load_ghost_module

mesh = np.concatenate(list(rocket(1.).values())); mesh *= 119 * .0254 / np.ptp(mesh[..., 1]); write_stl(work / 'rocket.stl', mesh); began = time.monotonic()
load_ghost_module('ghost_backend.assembly.mesh_estimate').estimate_body_from_mesh(work / 'rocket.stl', units='meters', output_grim=str(work / 'fine.grim'), frequencies_ghz=[3.], azimuths_deg=np.arange(3600) / 10, elevations_deg=[0.], bounces=int(sys.argv[1]) if len(sys.argv) > 1 else None)
grid = RcsGrid.load(str(work / 'fine.grim')); width = 8.6 / (119 * .0254 * 3)
print(f'{len(mesh):,} triangles, {time.monotonic() - began:.0f} s; peaks {width:.2f} degrees wide by the rule of the guide')
for name in ('VV', 'HH'):
    power = np.abs(grid.rcs[:, 0, 0, list(grid.polarizations).index(name)]) ** 2; top = int(power.argmax())
    low = top - next(k for k in range(1, 900) if power[top - k] < power[top] / 2); high = top + next(k for k in range(1, 900) if power[(top + k) % 3600] < power[top] / 2)
    print(f'{name}: average of all {10 * np.log10(power.mean()):.1f} dBsm; highest peak {10 * np.log10(power.max()):.1f} dBsm at {top / 10:.1f} degrees, {(high - low) / 10:.1f} degrees wide at half its power')
    for step in (5, 10, 20, 50, 100):
        some = 10 * np.log10([power[first::step].mean() for first in range(step)]); best = 10 * np.log10([power[first::step].max() for first in range(step)])
        print(f'   steps of {step / 10:g} degrees: average {some.min():.1f} to {some.max():.1f} dBsm, highest look {best.min():.1f} to {best.max():.1f} dBsm')
