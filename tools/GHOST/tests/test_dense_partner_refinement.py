"""A certified worker can spend a funded Dense partner booking on its refined mesh."""
from pathlib import Path
from queue import SimpleQueue
import unittest
from unittest.mock import patch

from ghost_backend.compressed.tile_processes import without_tile_processes
from ghost_backend.execution import frequency_sweep, options
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod import solver


class TestDensePartnerRefinement(unittest.TestCase):
    def test_refined_mesh_is_admitted_against_the_actual_worker_booking(self):
        fixture = (Path(solver.__file__).resolve().parents[1] / 'geometry/geometries'
                   / 'material_examples/type2_pec.geo')
        snapshot, base = load_geometry_snapshot(str(fixture), {})
        arguments = dict(geometry_snapshot=snapshot, material_base_dir=base, geometry_units='meters',
                         frequencies_ghz=[200.], elevations_deg=[0., 90.])
        profile = options.validate_options(dict(options.EFFICIENT_DEFAULTS, ram_budget_gib=5.5))

        def synthetic_fields(**kwargs):
            # The P2 and first P3 fields disagree, and both P3 fields agree.
            # Leave mesh forecasting, routing, and the real two-channel comparison in place.
            degree = options.current_options()['basis_order']
            amplitude = 2. if degree == 2 else 1.
            panels = round(1000 / kwargs['geometry_snapshot']['_2d_hp_coarsening'])
            samples = [dict(frequency_ghz=200., theta_inc_deg=a, theta_scat_deg=a,
                            rcs_amp_real=amplitude, rcs_amp_imag=0., rcs_linear=amplitude**2)
                       for a in kwargs['elevations_deg']]
            metadata = dict(panel_count=panels, polynomial_degree=degree, linear_node_count=panels*degree,
                            quality_gate={'passed': True}, quadrature_qualification=[{'qualified': True}])
            return dict(co_solved_samples={'VV': samples, 'HH': samples},
                        metadata=dict(metadata, channel_metadata={'VV': metadata, 'HH': metadata}))

        with without_tile_processes(), \
                patch.object(solver, '_detect_available_gb', return_value=16.), \
                patch('ghost_backend.execution.dense_memory.scratch_available', return_value=(False, 'no scratch')), \
                patch.object(frequency_sweep, '_PROGRESS', SimpleQueue()), \
                patch.object(solver, 'solve_monostatic_rcs_2d', side_effect=synthetic_fields):
            record, = frequency_sweep._plan(arguments, profile, True, [200.], workers=3, budget=4., cores=3)
            ordinary = record['memory_gib']
            funded = record['paired_memory_gib']
            self.assertGreater(funded, ordinary)
            for available, expected in ((ordinary, 'compressed'), (funded, 'dense')):
                with self.subTest(available=available):
                    job = dict(record)
                    frequency_sweep._fund_dense_partners([job], 1, available)
                    job.update(solver='solve_monostatic_rcs_2d_certified', arguments=arguments,
                               frequencies=[200.], options=profile, precision='double', certified=True)
                    metadata = frequency_sweep._compute(job)['result']['metadata']
                    steps = metadata['adaptive_mesh']['steps']
                    self.assertEqual([(s['polynomial_degree'], s['backend']) for s in steps],
                                     [(2, 'dense'), (3, 'dense'), (3, expected)])
                    self.assertGreater(steps[2]['panels'], steps[1]['panels'])
                    self.assertEqual(steps[2]['backend_selection']['admission_budget_gib'], available)
                    self.assertTrue(metadata['mesh_convergence_certified'])
                    for pol in ('VV', 'HH'):
                        self.assertTrue(metadata['mesh_convergence']['channels'][pol]['passed'])
