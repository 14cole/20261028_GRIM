"""The per-unit desktop/Slurm schedule must retain each backend's own peak."""
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ghost_backend.execution import dense_memory
from ghost_backend.execution.options import execution_scope
from ghost_backend.hpc.scheduler import predict_2d_resources_many
from ghost_backend.runs.batch import combine_channels


def plans(storage='auto', factor='automatic', safety=1.35, floor=.6):
    geometry = """Title: PEC triangle
Segment: outer 2
properties: 2 24 0 0 0
0 0 .02 .05
.02 .05 .1 0
.1 0 0 0
IBCS_Resistances:

Dielectrics:
"""
    with TemporaryDirectory() as directory:
        path = Path(directory) / 'triangle.geo'
        path.write_text(geometry)
        with execution_scope(dict(factorization=factor, dense_residual_storage=storage,
                                  mesh_strategy='global', basis_order=1), assembly_threads=1):
            return list(predict_2d_resources_many(str(path), [1.], ['TE', 'TM'], 'meters',
                1024, fine_factor=1.5, n_angles=4, safety=safety, floor_gb=floor,
                solver_method='experimental_cpu').values())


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


if __name__ == '__main__':
    unittest.main()
