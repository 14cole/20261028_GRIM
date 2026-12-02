"""A geometry-specific Dense preference must keep its Compressed retry funded."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ghost_backend.execution import options, policy, selection
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.hpc.scheduler import predict_2d_resources_many
from ghost_backend.linalg import residual_spool
from ghost_backend.runs.batch import combine_channels, select_batch_backends
from ghost_backend.twod import solver


def strip(mu=1.5):
    return f"""Title: open layer
Segment: layer 1
properties: 1 12 10 0 0
-.024 0 .027 .002
IBCS_Resistances:
10 thin_dielectric .0002 2

Dielectrics:
2 4 -.3 {mu} 0
"""


def request(mu=1.5):
    return dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(strip(mu))),
                frequencies_ghz=[2.], elevations_deg=[0., 45., 90.], geometry_units='meters')


def profile(**changes):
    settings = dict(options.EFFICIENT_DEFAULTS, factorization='automatic', mesh_strategy='global',
                    mesh_grading=False, basis_order=1, assembly_threads=1, blas_threads=1)
    return options.validate_options(dict(settings, **changes))


class TestNonlocalLayerRouting(unittest.TestCase):
    def test_exact_material_all_meshes_and_refreshed_and_legacy_forecasts(self):
        # Lower only the size cutoff to exercise the public routes on a small mesh.
        with patch.object(policy, 'AUTOMATIC_DENSE_LIMIT', 1), options.execution_scope(profile()):
            args = request()
            args['frequencies_ghz'] = [2., 3.]
            result = selection.select_backend(args, profile(), certified=True)
            self.assertTrue(result['ranking']['nonlocal_layer_lu_preference'])
            self.assertEqual({r['phase'] for r in result['meshes']}, {'base', 'fine'})
            self.assertEqual({r['frequency_ghz'] for r in result['meshes']}, {2., 3.})
            # One repriced row no longer supports the preference. The whole
            # request must discard its previous eligibility, including on cache reuse.
            result['meshes'][-1]['backend_memory_plans']['dense'].pop('nonlocal_layer_in_memory_lu')
            self.assertEqual(selection.rank_forecast(result, result['admission_budget_gib'])[0], 'compressed')
            self.assertNotIn('nonlocal_layer_in_memory_lu', result['candidates']['dense'])

            # TE still has twice the nodes here, but the material has no
            # magnetic contrast and its unrequested TM system would be local.
            result = selection.select_backend(dict(request(mu=1.), polarization='TE'), profile())
            row, = result['meshes']
            self.assertEqual(row['unknowns'], 2*row['resources']['nodes'])
            self.assertEqual(result['selected'], 'compressed')

    def test_disk_hierarchical_and_missing_headroom_exclusions(self):
        with patch.object(policy, 'AUTOMATIC_DENSE_LIMIT', 1):
            for storage, threshold in [('disk', ''), ('auto', '1')]:
                opts = profile(dense_residual_storage=storage)
                with self.subTest(storage=storage, threshold=threshold), \
                        patch.dict('os.environ', GHOST_HIERARCHICAL_MIN_UNKNOWNS=threshold), \
                        options.execution_scope(opts):
                    result = selection.select_backend(request(), opts)
                    self.assertEqual(result['selected'], 'compressed')
        # Both fit the hard limit but neither fits the margin, or the backup
        # costs more RAM than the batch worker's selected-Dense reservation.
        for dense, compressed, budget in [(9., 8.5, 10.), (4., 4.5, 10.), (9., 2., 10.)]:
            candidates = {'dense': dict(cost=1., peak_gb=dense, nonlocal_layer_in_memory_lu=True),
                          'compressed': dict(cost=2., peak_gb=compressed)}
            self.assertEqual(policy.rank_automatic(candidates, budget, 12000)[0], 'compressed')

    def test_later_mesh_or_live_headroom_can_revoke_dense_attempt(self):
        winning = {'ranking': {'nonlocal_layer_lu_preference': True}}
        with policy.layer_lu_attempt(winning, 'dense'):
            eligible = dict(nonlocal_layer_in_memory_lu=True, capacity_bytes=100, peak_bytes=80)
            policy.check_layer_lu_attempt(eligible)
            for later in (dict(eligible, nonlocal_layer_in_memory_lu=False), dict(eligible, peak_bytes=81)):
                with self.assertRaises(MemoryError):
                    policy.check_layer_lu_attempt(later)
            # Thin layers stay on the certified linear pair. Both nested
            # solves inherit the parent's requirement and each live mesh is checked.
            with policy.layer_lu_attempt(None, 'dense'):
                with self.assertRaises(MemoryError):
                    policy.check_layer_lu_attempt(dict(eligible, nonlocal_layer_in_memory_lu=False))
            for ordinary, mode in [({}, 'dense'), (winning, 'compressed')]:
                with policy.layer_lu_attempt(ordinary, mode):
                    self.assertFalse(policy.layer_lu_required())
                self.assertTrue(policy.layer_lu_required())
        self.assertFalse(policy.layer_lu_required())

    def test_batch_requires_all_channels_and_current_in_memory_policy(self):
        with TemporaryDirectory() as directory, patch.object(policy, 'AUTOMATIC_DENSE_LIMIT', 1):
            path = Path(directory) / 'layer.geo'
            path.write_text(strip())
            opts = profile()
            with options.execution_scope(opts):
                plans = list(predict_2d_resources_many(str(path), [2.], ['TE','TM'], 'meters', 1024,
                    fine_factor=1.5, n_angles=3, solver_method='experimental_cpu').values())
                unpadded = list(predict_2d_resources_many(str(path), [2.], ['TE','TM'], 'meters', 1024,
                    fine_factor=1.5, n_angles=3, solver_method='experimental_cpu', safety=1, floor_gb=0).values())
            for plan in unpadded:
                self.assertNotIn('nonlocal_layer_in_memory_lu', plan['backend_candidates']['dense']['memory_estimate'])
            for plan in plans:
                self.assertTrue(plan['backend_candidates']['dense']['memory_estimate']['nonlocal_layer_in_memory_lu'])
            def pick(settings):
                record = dict(combine_channels(plans, 3, 1.5), unit='co-polarized')
                choices, _ = select_batch_backends([record], 1, 1, 10., settings)
                return choices['co-polarized']
            self.assertTrue(pick(opts)['ranking']['nonlocal_layer_lu_preference'])
            self.assertEqual(pick(profile(dense_residual_storage='disk'))['selected'], 'compressed')
            # Old and mixed-channel schedules must use their previous rule.
            plans[0]['backend_candidates']['dense']['memory_estimate'].pop('nonlocal_layer_in_memory_lu')
            self.assertEqual(pick(opts)['selected'], 'compressed')

    def test_public_fixed_and_certified_attempts_keep_existing_retry(self):
        for solve, strategy in [(solver.solve_monostatic_rcs_2d_survey, 'global'),
                                (solver.solve_monostatic_rcs_2d_certified, 'global'),
                                (solver.solve_monostatic_rcs_2d_certified, 'adaptive')]:
            with self.subTest(solver=solve.__name__, strategy=strategy), patch.object(policy, 'AUTOMATIC_DENSE_LIMIT', 1):
                args, opts = request(), profile(mesh_strategy=strategy)
                with patch.object(residual_spool, 'auto_spooled', side_effect=AssertionError('unexpected spool')):
                    result = solve(**args, execution_options=opts)
                self.assertEqual(result['metadata']['backend_selection']['selected'], 'dense')
                if strategy == 'adaptive':
                    self.assertFalse(result['metadata']['adaptive_mesh']['used'])
                    self.assertIn('Thin-layer', result['metadata']['adaptive_mesh']['reason'])
                original_copy = residual_spool.copy_for_lu
                def lost_memory(matrix):
                    if policy.layer_lu_required():
                        raise MemoryError('test loss of the in-memory factor workspace')
                    return original_copy(matrix)
                with patch.object(residual_spool, 'copy_for_lu', lost_memory):
                    retry = solve(**args, execution_options=opts)
                decision = retry['metadata']['backend_selection']
                self.assertEqual((decision['initial_selection'], decision['selected']), ('dense', 'compressed'))
                self.assertEqual(decision['failed_attempts'][0]['error'], 'MemoryError')
                self.assertFalse(policy.layer_lu_required())


if __name__ == '__main__':
    unittest.main()
