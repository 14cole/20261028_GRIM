"""Optional Dense partner matrices must fit without displacing frequency workers."""
from concurrent.futures import Future
from pathlib import Path
import unittest
from unittest.mock import patch

from ghost_backend.execution import frequency_sweep, options, selection
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod import solver


GIB = 1024**3


class TestDensePoolPartner(unittest.TestCase):
    def dispatch(self, estimates, budget, *, recovery=True, retained_gib=0., mode='automatic',
                 precision='double', spool_bytes=()):
        # Exercise forecast consumption, width selection, and the actual grants
        # in worker payloads. Only the numerical forecast and processes are fake.
        frequencies = list(range(1, len(estimates) + 1))
        profile = options.validate_options(dict(options.EFFICIENT_DEFAULTS, factorization=mode))
        sent = {}

        def forecast(arguments, _options, _certified):
            f, = arguments['frequencies_ghz']
            lean, partner = estimates[f - 1]
            # Decreasing costs keep dispatch order predictable even when future
            # workers require more RAM than those in the first group.
            dense = dict(peak_gb=lean / 1.25, cost=100 - f)
            plan = {'paired_worker_reservation_bytes': int(partner * GIB)} if partner else {}
            mesh = dict(polarization='TE', formulation='multi_region', backend_memory_plans={'dense': plan})
            meshes = [mesh]
            if spool_bytes and spool_bytes[f - 1]:
                meshes.append(dict(backend_memory_plans={'dense': {'temporary_disk_bytes': spool_bytes[f - 1]}}))
            return dict(selected='dense', candidates={'dense': dense}, meshes=meshes, retry_order=[])

        def submit(_function, payload):
            f = payload['frequency']
            sent[f] = payload['memory_gib']
            ready = Future()
            ready.set_result(dict(frequency=f, result=None if recovery else {'f': f}, profile=None, warning=None))
            return ready

        with patch.object(options, 'fresh_cpu_budget', return_value=2), \
                patch.object(options, 'blas_core_budget', return_value=2), \
                patch.object(selection, 'select_backend', side_effect=forecast), \
                patch('ghost_backend.twod.checkpoints._retained_bytes', return_value=int(retained_gib * GIB / 2)), \
                patch.object(frequency_sweep, 'ProcessPoolExecutor') as pool:
            pool.return_value.submit.side_effect = submit
            result = frequency_sweep.compute_parallel(
                solver.solve_monostatic_rcs_2d, dict(frequencies_ghz=frequencies, elevations_deg=[0.]),
                None, None, profile, precision, False, 'auto', budget,
                recovery_directory='test-run' if recovery else None)
        self.assertEqual(result['completed'], frequencies)
        self.details = result['details']
        self.assertEqual(self.details['maximum_active_workers'], 2)
        self.assertLessEqual(self.details['peak_reserved_gib'], budget)
        return [sent[f] for f in frequencies]

    def test_recovery_sweep_funds_the_largest_possible_pair(self):
        estimates = [(1., 1.5), (1., 1.25), (1., 2.)]
        # All pairs of target bookings fit (including two interpreter slots).
        self.assertEqual(self.dispatch(estimates, 4.5), [1.5, 1.25, 2.])
        # The first pair fits, but pairing jobs 1 and 3 would exceed the grant.
        self.assertEqual(self.dispatch(estimates, 4.5 - 1 / GIB), [1., 1., 1.])

    def test_missing_optional_forecast_keeps_its_existing_booking(self):
        estimates = [(1., 1.5), (1.25, None)]
        for mode in ('automatic', 'dense'):
            with self.subTest(mode=mode):
                self.assertEqual(self.dispatch(estimates, 3.75, mode=mode), [1.5, 1.25])

    def test_disk_and_memory_workers_share_ram_and_scratch(self):
        spool = 64 * 1024**2
        estimates = [(1.25, 3.), (1.25, 3.), (1., 1.75)]
        # Only one spool fits. Both disk frequencies also have a RAM-backed
        # mesh stage, but only the fully RAM-backed frequency may upgrade.
        with patch.object(frequency_sweep, '_scratch_capacity', return_value=spool):
            for budget, last_booking in ((4., 1.75), (4. - 1 / GIB, 1.)):
                with self.subTest(budget=budget):
                    bookings = self.dispatch(estimates, budget, spool_bytes=(spool, spool, 0))
                    self.assertEqual(bookings, [1.25, 1.25, last_booking])
                    self.assertEqual(self.details['peak_reserved_scratch_bytes'], spool)
                    self.assertEqual(self.details['peak_reserved_gib'],
                                     2 * frequency_sweep.WORKER_GIB + 1.25 + last_booking)

    def test_mixed_worker_keeps_lean_booking_despite_double_forecast(self):
        estimates = [(1., 1.5), (1., 1.5)]
        self.assertEqual(self.dispatch(estimates, 5., mode='dense', precision='mixed'), [1., 1.])

    def test_in_memory_results_limit_the_final_wave(self):
        estimates = [(1., 1.5)] * 4
        self.assertEqual(self.dispatch(estimates, 4.25, recovery=False, retained_gib=.25),
                         [1., 1., 1.5, 1.5])
        self.assertEqual(self.dispatch(estimates, 4.25 - 1 / GIB, recovery=False, retained_gib=.25),
                         [1., 1., 1., 1.])

    def test_real_geometry_forecast_only_prices_useful_in_memory_lu_partner(self):
        fixtures = Path(solver.__file__).resolve().parents[1] / 'geometry/geometries/material_examples'
        for geometry, storage, eligible in (
                ('type2_pec.geo', 'auto', True),
                ('type2_pec.geo', 'memory', True),
                ('type2_pec.geo', 'disk', False),
                ('type3_bulk_dielectric.geo', 'memory', False),
                ('type5_two_dielectrics.geo', 'memory', False)):
            with self.subTest(geometry=geometry, storage=storage):
                snapshot, base = load_geometry_snapshot(str(fixtures / geometry), {})
                arguments = dict(geometry_snapshot=snapshot, geometry_units='meters', material_base_dir=base,
                                 frequencies_ghz=[1.], elevations_deg=[0., 90.])
                profile = options.validate_options(dict(options.EFFICIENT_DEFAULTS, mesh_strategy='global',
                                                        dense_residual_storage=storage))
                with options.execution_scope(profile), \
                        patch.object(solver, '_solve_memory_limit_gb', return_value=8.), \
                        patch('ghost_backend.execution.dense_memory.scratch_available', return_value=(True, None)):
                    rows = selection.select_backend(arguments, profile)['meshes']
                if geometry == 'type5_two_dielectrics.geo':
                    self.assertTrue(all(row['formulation'] == 'multi_region' for row in rows))
                for row in rows:
                    plan = row['backend_memory_plans']['dense']
                    extra = plan.get('paired_worker_reservation_bytes', 0)
                    if eligible and row['polarization'] == 'TE':
                        self.assertGreaterEqual(int(extra * (1 - plan['selection_margin_fraction'])),
                                                plan['peak_bytes'] + plan['matrix_bytes'])
                    else:
                        self.assertEqual(extra, 0)


if __name__ == '__main__':
    unittest.main()
