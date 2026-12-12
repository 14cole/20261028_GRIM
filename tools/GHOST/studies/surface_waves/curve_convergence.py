"""Compare complex PEC fields with exact circular backscatter at fixed panel count."""
import json
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.curves import circular_arc_pairs
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.validation.cylinder import pec_cylinder_backscatter_amplitude


def run():
    frequency = 40.
    radius = 1.25  # inches
    angles = np.linspace(0., 360., 73, endpoint=False).tolist()
    for sides, panels in ((180, 720), (180, 1440), (360, 720), (720, 720)):
        snapshot, directory = load_geometry_snapshot(
            str(Path(__file__).with_name('geometries') / 'pec_cylinder.geo'), {})
        contour = snapshot['segments'][0]
        contour['point_pairs'] = circular_arc_pairs(radius, start_deg=180., sweep_deg=-360., segments=sides)
        contour['properties'][1] = str(panels//sides)
        options = dict(factorization='dense', basis_order=1, blas_threads=1, assembly_threads=1)
        with execution_scope(options, limit_blas=True):
            start = time.perf_counter()
            result = solve_monostatic_rcs_2d(snapshot, [frequency], angles, material_base_dir=directory,
                                              compute_condition_number=True)
            elapsed = time.perf_counter()-start
        if result['metadata']['panel_count'] != panels or not result['metadata']['quality_gate']['passed']:
            raise ValueError('Unexpected panel count or failed solver check.')
        for channel, pol in (('VV', 'TE'), ('HH', 'TM')):
            rows = result['co_solved_samples'][channel]
            field = np.array([complex(row['rcs_amp_real'], row['rcs_amp_imag']) for row in rows])
            exact = pec_cylinder_backscatter_amplitude(radius*.0254, frequency*1e9, pol)
            ratio = field/exact
            yield dict(sides=sides, panels=panels, channel=channel, solve_seconds=elapsed,
                       max_relative_error=float(np.max(abs(ratio-1))),
                       max_phase_deg=float(np.max(abs(np.angle(ratio, deg=True)))),
                       max_width_db=float(np.max(abs(20*np.log10(abs(ratio))))))


if __name__ == '__main__':
    for record in run():
        print(json.dumps(record), flush=True)
