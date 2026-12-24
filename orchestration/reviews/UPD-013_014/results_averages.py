"""Averages of the Results table: a compared file with its own azimuths, and a look stored at -180 and 180.

A: the same pattern stored on the vehicle's 5 degree grid and on three other grids. All averages must agree.
B: a nose sector plus one look at the tail, stored twice. The repeat must change nothing.
"""
import numpy as np
from PySide6.QtWidgets import QApplication
from GRIM_Backend.assembly import response_comparison as rc

app = QApplication([])
db = lambda power: 10 * np.log10(power)
pattern = lambda az: 10 * np.cos(np.radians(az) / 2) ** 20 + .1

page, built = rc.ResponseComparison(), np.arange(0, 360, 5.)
truth = db(pattern(np.arange(0, 360, .01)).mean())
print(f'A  right for every row: {truth:.2f} dBsm')
for name, az in (('0.5 deg near the nose, else 5', np.unique(np.r_[built, np.arange(0, 30, .5), np.arange(330, 360, .5)])),
                 ('7 deg', np.arange(0, 358, 7.)), ('0.7 deg', np.round(np.arange(0, 360, .7), 6))):
    page._last_result = dict(axes=(built, 0, 0, 0), errors=[], curves=[
        (rc.WHOLE, 'vehicle', built, db(pattern(built))), (('variant', 'v'), 'compared file', az, db(pattern(az)))])
    page._collect(True)
    print(f'   compared file on {name}:', ', '.join(f"{row['label']} {row['statistics']['average']:.2f}" for row in page._rows))

az = np.r_[-180., np.arange(-60, 61, 5.), 180.]
power = np.ones(len(az)); power[[0, -1]] = 100.
print(f'B  all angles {rc.range_statistics(az, power, np.ones(len(az), bool))["average"]:.2f}, right {db((25 + 100) / 26):.2f} dBsm')
try:
    print(f'   tail {rc.range_statistics(az, power, rc.within_angles(az, 135, 225))["average"]:.2f}, right 20.00 dBsm')
except ZeroDivisionError as problem:
    print('   tail: ZeroDivisionError,', problem, '| right 20.00 dBsm')
