"""The per-unit desktop/Slurm schedule must retain each backend's own peak."""
import json
import math
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ghost_backend.execution import dense_memory
from ghost_backend.execution.options import allocated_memory_budget, execution_scope
from ghost_backend.hpc.scheduler import predict_2d_resources_many
from ghost_backend.runs.batch import combine_channels, fixed_dense_reservations
from ghost_backend.runs.execution import unit_execution


TRIANGLE = """Title: PEC triangle
Segment: outer 2
properties: 2 24 0 0 0
0 0 .02 .05
.02 .05 .1 0
.1 0 0 0
IBCS_Resistances:

Dielectrics:
"""


def plans(storage='auto', factor='automatic', safety=1.35, floor=.6):
    with TemporaryDirectory() as directory:
        path = Path(directory) / 'triangle.geo'
        path.write_text(TRIANGLE)
        with execution_scope(dict(factorization=factor, dense_residual_storage=storage,
                                  mesh_strategy='global', basis_order=1), assembly_threads=1):
            return list(predict_2d_resources_many(str(path), [1.], ['TE', 'TM'], 'meters',
                1024, fine_factor=1.5, n_angles=4, safety=safety, floor_gb=floor,
                solver_method='experimental_cpu').values())


def run_local_dense_sweep(directory):
    # The desktop driver freezes its runtime and changes process-wide settings.
    from ghost_backend import run_local_monostatic as settings
    from ghost_backend.runs import local_twod_driver as driver
    root = Path(directory)
    controls = dict(vars(settings), FRD_DIR=str(root/'FRD'), OPN_DIR=str(root/'OPN'),
                    OUTPUT_DIR=str(root/'output'), FREQUENCIES_GHZ=[1.], AZIMUTHS_DEG=[0., 90.],
                    GEOMETRY_UNITS='meters', MESH_CERTIFICATION=False, FACTORIZATION='dense',
                    MESH_STRATEGY='global', BASIS_ORDER=1, MESH_GRADING=False,
                    WORKERS=1, PLANNING_WORKERS=1, MAX_SOLVE_GB=.7)
    driver.configure(controls, script=settings.__file__)
    driver.main()


class TestBatchDenseForecast(unittest.TestCase):
    def test_backend_peaks_and_certified_channel_combination(self):
        both = plans()
        for unit in both:
            dense, compressed = (unit['backend_candidates'][m] for m in ('dense', 'compressed'))
            plan = dense['memory_estimate']
            self.assertEqual(plan['model'], dense_memory.MODEL)
            self.assertTrue(plan['submission_planning'])
            self.assertEqual(plan['peak_bytes'],
                             math.ceil(.6*dense_memory.GIB + 1.35*plan['solver_peak_bytes']))
            self.assertEqual(dense['peak_gb'], max(plan['phase_bytes'].values())/dense_memory.GIB)
            self.assertEqual(plan['peak_bytes'], max(plan['certification_mesh_peak_bytes'].values()))
            self.assertEqual(compressed['memory_estimate']['model'], 'compressed_phase_v2')
            self.assertNotEqual(compressed['peak_gb'], dense['peak_gb'])
        group = combine_channels(both, 4, 1.5)
        self.assertEqual(group['backend_candidates']['dense']['peak_gb'],
                         max(row['backend_candidates']['dense']['peak_gb'] for row in both))

    def test_reject_invalid_reservation_padding(self):
        for safety, floor in ((.9, 0.), (math.nan, 0.), (math.inf, 0.), (1., -1.),
                              (1., math.nan), (1., math.inf)):
            with self.subTest(safety=safety, floor=floor), self.assertRaises(ValueError):
                plans(factor='dense', safety=safety, floor=floor)

    def test_fixed_dense_remote_submission_prices_ram_even_for_disk_request(self):
        unit, _ = plans(storage='disk', factor='dense')
        plan = unit['memory_estimate']
        self.assertEqual(plan['model'], dense_memory.MODEL)
        self.assertEqual(plan['residual_storage_requested'], 'disk')
        self.assertEqual(plan['residual_storage'], 'memory')
        self.assertEqual(plan['temporary_disk_bytes'], 0)
        self.assertFalse(plan['scratch_checked'])

    def test_only_funded_fixed_dense_plans_receive_a_worker_reservation(self):
        group = dict(unit='current', **combine_channels(plans(factor='dense'), 4, 1.5))
        self.assertEqual(group['peak_model'], dense_memory.MODEL)
        peak = group['peak_gb']
        rows = [group, dict(unit='legacy', peak_gb=peak), dict(group, unit='larger', peak_gb=peak*2),
                dict(group, unit='zero', peak_gb=0.)]
        self.assertEqual(fixed_dense_reservations(rows, peak), {'current': peak})
        for mode in ('automatic', 'compressed'):
            self.assertNotIn('peak_model', combine_channels(plans(factor=mode), 4, 1.5))

        @unit_execution
        def worker(unit, context, destination):
            return allocated_memory_budget()

        for mode, grant, expected in [('dense', None, None), ('dense', 0., None),
                                      ('dense', peak, peak), ('compressed', peak, None)]:
            with self.subTest(mode=mode, grant=grant):
                context = dict(execution_options={'factorization': mode}, forecast_peak_gib=peak)
                if grant is not None:
                    context['dense_reservation_gib'] = grant
                self.assertEqual(worker({}, context, None), expected)

    def test_fixed_dense_pool_worker_enforces_booking_and_lower_site_cap(self):
        import numpy as np
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'FRD').mkdir()
            (root/'OPN').mkdir()
            (root/'FRD'/'triangle.geo').write_text(TRIANGLE)
            with ProcessPoolExecutor(1, mp_context=multiprocessing.get_context('spawn')) as executor:
                executor.submit(run_local_dense_sweep, directory).result()
            run, = (root/'output').glob('run_*')
            record, = json.loads((run/'schedule.json').read_text())['units']
            artifact, = (run/'results').rglob('*.grim')
            with np.load(artifact) as payload:
                meta = json.loads(str(payload['solver_metadata_json']))['metadata']
        self.assertGreater(record['peak_gb'], .7)
        self.assertEqual(meta['execution_memory_reservation_gib'], record['peak_gb'])
        paired, = [e for e in meta['experimental_cpu']['memory_estimates']
                   if e.get('method') == 'paired_polarization_assembly']
        self.assertEqual(paired['admission_limit_gib'], .7)


if __name__ == '__main__':
    unittest.main()
