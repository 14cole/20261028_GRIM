"""A thin metal cylinder solved by GHOST 2-D and saved as a file, seen from four sides: where do Azimuth vs. Downrange, ISAR and the
Time Gate have it?

The cylinder stands at X = 0.20 m (toward azimuth 0) and Y = 0.35 m (toward azimuth 90), radius 10 mm. The first echo comes from its near
side, so away from the radar it is at -0.21, -0.36, +0.19 and +0.34 m seen from 0, 90, 180 and 270 degrees. Run it with run.sh.
"""
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
import probe_kit  # noqa: F401  (offscreen Qt, paths)
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import time_gate
from GRIM_Backend.plotting.modes.az_vs_range_mode import prepare_azimuth_range
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest

GHOST = Path(sys.modules['GRIM_Backend'].__path__[0]).parent / 'tools' / 'GHOST'
sys.path.insert(0, str(GHOST))
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.io.grim import export_result_to_grim
from ghost_backend.twod.solver import solve_monostatic_rcs_2d

X, Y, R = .20, .35, .01
EXPECTED = {0.: -X - R, 90.: -Y - R, 180.: X - R, 270.: Y - R}
turn = -2 * np.pi * np.arange(25) / 24
points = [(X + R * np.cos(a), Y + R * np.sin(a)) for a in turn]
text = '\n'.join(['Title: t', 'Segment: metal', 'properties: 2 1 0 0 0', *(' '.join(f'{v:.15g}' for v in (*a, *b)) for a, b in zip(points, points[1:])),
                  'IBCS_Resistances:', '', 'Dielectrics:', ''])
snapshot = build_geometry_snapshot(*parse_geometry(text))
frequency = np.linspace(8., 12., 41)
wrong = 0
for side, expected in EXPECTED.items():
    result = solve_monostatic_rcs_2d(snapshot, frequency.tolist(), (side + np.arange(-6., 6.1, 1.)).tolist(), geometry_units='meters')
    with tempfile.TemporaryDirectory() as folder:
        grid = RcsGrid.load(export_result_to_grim(result, str(Path(folder) / 'cylinder.grim'))[0])
    line = f'seen from {side:3.0f}: expected {expected:+.2f} m |'
    for pol in range(len(grid.polarizations)):
        # At the edges of the image a point spreads over neighbouring rows; the middle azimuth is the one looked at.
        middle = int(np.argmin(np.abs((np.asarray(grid.azimuths) - side + 180) % 360 - 180)))
        plan = PlotPlan('cylinder', grid, (np.arange(len(grid.azimuths)), [0], np.arange(len(grid.frequencies)), [pol]))
        panel = prepare_azimuth_range(PlotRequest('az_vs_range', grid, (plan,), options={'window': 'Hanning', 'unit_scale': 1.0})).items[0]
        place = panel['range_axis'][panel['display'][middle].argmax()]
        kept = [np.nanmean(time_gate(grid, start_m=c - .1, stop_m=c + .1).power[:, :, :, pol]) for c in (expected, -expected)]
        gate = expected if kept[0] > kept[1] else -expected
        line += f' {grid.polarizations[pol]}: Downrange {place:+.3f}, Time Gate {gate:+.2f} ({10 * np.log10(max(kept) / min(kept)):.0f} dB)'
        bad = abs(place - expected) > .02 or gate != expected
        wrong += bad
        line += ' WRONG' if bad else ''
    print(line)
print('all right' if not wrong else f'{wrong} of 8 wrong')
probe_kit.leave(1 if wrong else 0)
