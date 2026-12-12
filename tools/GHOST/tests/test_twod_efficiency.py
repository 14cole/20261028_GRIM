"""Run from tools/GHOST with python -m unittest discover -s tests -v."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.execution import dense_memory as memory
from ghost_backend.execution.options import execution_scope
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.execution.recovery_export import export_run
from ghost_backend.io import grim
from ghost_backend.linalg.dense import DenseFactor
from ghost_backend.linalg.sweep import solve
from ghost_backend.twod import basis, solver
from ghost_backend.twod.assembly.mass import add_mass
from ghost_backend.twod.formulations import sheet
from ghost_backend.twod.samples import compact_samples
from scripts.benchmark_twod import geometry


def fields(result):
    return np.array([complex(row['rcs_amp_real'], row['rcs_amp_imag']) for row in result['samples']])


def run_grid(snapshot, directory, freq=4., *, options=None, angles=(1., 1.0000004, 34., 80.)):
    settings = dict(angle_batch_size=3, assembly_threads=1, blas_threads=1, factorization='dense')
    settings.update(options or {})
    with execution_scope(settings, limit_blas=True):
        return solver.solve_bistatic_rcs_2d(snapshot, [freq], list(angles), [62., 0., 18.],
            material_base_dir=directory, compute_condition_number=True)


class DenseAccuracy(unittest.TestCase):
    def test_quiet_column_retried_even_when_physical_error_is_small(self):
        a = np.eye(512, dtype=complex)
        a[2, 2] = 1e8
        b = np.zeros((512, 64), complex)
        b[:2] = 1.
        b[:, -1] *= 1e-8
        b[1, -1] += 1e-15
        diagnostics = {}
        factor = DenseFactor(a, diagnostics)
        x = solve(factor, b, setting='auto')
        record = factor.event['sweep_compression']
        self.assertGreater(record['max_reconstructed_backward_error'], 1e-8)
        self.assertEqual(record['fallback_columns'], 1)
        self.assertEqual(record['solved_columns'], 2)
        np.testing.assert_allclose(x, b, atol=0, rtol=2e-15)
        self.assertLess(diagnostics['linear_equilibrated_backward_error'], 1e-12)

    def test_last_residual_block_and_zero_columns(self):
        a = np.eye(12, dtype=complex)
        factor = DenseFactor(a, {})
        b = np.zeros((12, 9), complex)
        x = b.copy()
        x[0, -1] = 1.
        residual = x-b
        residual[1, -2] = np.nan
        with patch('ghost_backend.linalg.dense._RESIDUAL_CHECK_BYTES', 1):
            for errors in factor.backward_errors_by_column(x, b, residual):
                np.testing.assert_array_equal(errors, [0.]*7+[np.inf, 1.])

    def test_load_scatter_at_regular_nodes_and_junctions(self):
        from ghost_backend.twod.assembly.kernels import _add_load, _load_rows
        rng = np.random.default_rng(65)
        for ids in ([0], [1, 2, 3], [1, 3, 5], [3, 2, 1], [0, 1, 0], [1, 1, 1], [5, 0]):
            values = rng.normal(size=(len(ids), 32)) + 1j*rng.normal(size=(len(ids), 32))
            actual = np.ones((6, 32), complex)
            expected = actual.copy()
            np.add.at(expected, ids, values)
            _add_load(actual, _load_rows(np.array(ids)), values)
            np.testing.assert_array_equal(actual, expected)

    def test_short_and_long_moments_against_gauss_64(self):
        points, weights = np.polynomial.legendre.leggauss(64)
        directions = np.array([[1., 0.], [-1., 0.], [0., 1.], [1e-15, 1.], [.6, -.8]])
        lengths = np.array([1., .125])
        centers = np.array([[0., .125], [.4, -1.]])
        edges = np.array([[1., 0.], [-.075, .1]])
        for degree in (2, 3):
            # Independent direct Lagrange products in the endpoint-first ordering.
            nodes = basis.abscissae(degree)
            phi = np.array([np.prod([((points+1)/2-y)/(x-y) for y in nodes if y != x], axis=0)
                            for x in nodes])
            xyz = centers[:, None] + .5 * points[None, :, None] * edges[:, None]
            for k in (0., 1e-13, -3., 2.999999, 3., 3.000001, 9.):
                expected = np.einsum('p,ij,pjk,j->pik', lengths, phi,
                                     np.exp(1j*k*(xyz @ directions.T)), .5*weights)
                actual = basis.plane_wave_moments(centers, edges, lengths, k, directions, degree)
                np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-14)
            with self.assertRaises(ValueError):
                basis.plane_wave_moments(centers, edges, lengths, 300., directions, degree)


class MemoryPlan(unittest.TestCase):
    def price(self, storage, capacity, scratch=True, extra=0):
        d = 2048
        matrix = 16*d*d
        with execution_scope(dict(dense_residual_storage=storage, factorization='dense')), \
                patch.object(solver, '_solve_memory_limit_gb', return_value=capacity/memory.GIB), \
                patch.object(memory, 'scratch_available', return_value=(scratch, None)):
            return memory.forecast(d, 128, 128, matrix, 2*matrix+128*192*d, extra, True)

    def test_ram_width_reduction(self):
        d = 2048
        target = 128*memory.MIB + 2*16*d*d + 96*192*d
        extra = 384*memory.MIB
        target += extra
        plan = self.price('auto', target, extra=extra)
        self.assertEqual(plan['angle_batch_size'], 96)
        self.assertEqual(plan['residual_storage'], 'memory')
        self.assertEqual(plan['peak_bytes'], target)

    def test_narrow_batch_must_cover_the_lu_copy_margin(self):
        d = 2048
        target = 128*memory.MIB + 2*16*d*d + 96*192*d
        plan = self.price('auto', target)
        self.assertEqual(plan['residual_storage'], 'disk')
        self.assertEqual(plan['angle_batch_size'], 128)
        self.assertGreater(plan['temporary_disk_bytes'], 0)

    def test_disk_pair_budget_release_and_failed_scratch(self):
        plan = self.price('disk', memory.GIB)
        self.assertEqual(plan['residual_storage'], 'disk')
        peak = plan['peak_bytes']
        with patch.object(memory, 'current', return_value=plan):
            self.assertTrue(memory.pair(2048, True))
            self.assertEqual(plan['peak_bytes'], peak + plan['matrix_bytes'])
            plan['selection_target_bytes'] = plan['peak_bytes']-1
            self.assertFalse(memory.pair(2048, True))
            self.assertEqual(plan['peak_bytes'], peak)
        self.assertFalse(self.price('disk', memory.GIB, False)['allow_optional_partner'])
        self.assertFalse(self.price('disk', peak)['allow_optional_partner'])

    def test_live_partner_refusal_preserves_fields(self):
        g, d = geometry()
        reference = run_grid(g, d)
        original = memory.admit_regional_matrices
        attempts = []

        def decline(dofs, count=1):
            if count == 2:
                attempts.append(count)
                raise MemoryError('injected live pressure')
            return original(dofs, count)

        with patch.object(memory, 'admit_regional_matrices', side_effect=decline):
            fallback = run_grid(g, d)
        self.assertEqual(attempts, [2])
        np.testing.assert_allclose(fields(fallback), fields(reference), rtol=1e-11, atol=1e-12)


    def test_failed_pair_allocation_retries_one_system(self):
        from ghost_backend.twod.assembly import scatter
        g, d = geometry()
        reference = run_grid(g, d)
        with patch.object(scatter, 'assemble_pair', side_effect=MemoryError('injected failure')) as fail:
            recovered = run_grid(g, d)
        self.assertEqual(fail.call_count, 1)
        np.testing.assert_allclose(fields(recovered), fields(reference), rtol=1e-11, atol=1e-12)


class MixedSystem(unittest.TestCase):
    def test_fused_matches_separate_element_operators(self):
        combined = sheet._combined_matrix
        tested = []

        def compare(mesh, pol, k, signs, obs_order, src_order):
            tm = pol == 'TM'
            args = dict(obs_order=obs_order, src_order=src_order)
            if tm:
                first, _ = solver._assemble_linear_operator_matrices(mesh, k, False,
                    compute_double_layer=False, **args)
            else:
                first = solver._assemble_linear_hypersingular_matrix(mesh, k, **args)
            _, kernel = solver._assemble_linear_operator_matrices(mesh, k, not tm,
                source_element_mask=signs['mask'], compute_single_layer=False, **args)
            coupling = 1/(1j*k) if tm else 1j*k
            add_mass(first, mesh, .5*coupling, signs['mask'].astype(float))
            for sign in (1., -1.):
                variant = dict(signs, node_sigma=sign*np.abs(signs['node_sigma']))
                actual = combined(mesh, pol, k, variant, obs_order, src_order)
                expected = first + sign*(coupling if tm else -coupling)*kernel
                np.testing.assert_allclose(actual, expected, rtol=1e-11, atol=1e-13*np.max(abs(first)))
                self.assertTrue(actual.flags.f_contiguous and actual.flags.owndata)
            tested.append(pol)
            return combined(mesh, pol, k, signs, obs_order, src_order)

        with patch.object(sheet, '_combined_matrix', side_effect=compare):
            run_grid(*geometry(True))
        self.assertCountEqual(tested, ['TE', 'TM'])

    def test_per_angle_residual_and_streamed_cuts(self):
        g, d = geometry(True)
        plain = run_grid(g, d)
        with compact_samples():
            compact = run_grid(g, d)
        np.testing.assert_array_equal(fields(compact), fields(plain))
        for channel in ('VV', 'HH'):
            rows = compact['co_solved_samples'][channel]
            values = np.array([row['linear_residual'] for row in rows]).reshape(4, 3)
            np.testing.assert_array_equal(values, np.broadcast_to(values[:, :1], values.shape))
            self.assertGreater(len(set(values[:, 0])), 1)
        self.assertEqual(compact['metadata']['residual_norm_max'],
                         max(row['linear_residual'] for row in compact['samples']))


class BistaticPublication(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot, cls.directory = geometry()
        cls.angles = [1.0000004, 1.]
        with compact_samples():
            cls.results = [run_grid(cls.snapshot, cls.directory, freq, angles=cls.angles)
                           for freq in (4., 5.)]

    def test_collision_and_legacy_diagnostics(self):
        result = self.results[0]
        with TemporaryDirectory() as tmp:
            for version, scope in [(2, None), (2, 'all'), (1, None)]:
                files = grim.export_result_to_grim(result, str(Path(tmp)/'test.grim'),
                    format_version=version, bistatic_diagnostics=scope,
                    preserve_raw_complex_amplitude=True)
                self.assertEqual([Path(f).stem for f in files],
                                 ['test_inc_1_cut000000', 'test_inc_1_cut000001'])
                for angle, path in zip(sorted(self.angles), files):
                    with np.load(path, allow_pickle=False) as data:
                        meta = json.loads(str(data['solver_metadata_json']))
                        self.assertIn(f'theta_inc_deg={angle!r}', str(data['history']))
                        records = meta['sample_diagnostics']
                        if version == 2 and scope is None:
                            self.assertEqual(meta['incidence_angle_deg'], angle)
                            self.assertEqual(meta['sample_diagnostics_scope'], 'incidence')
                            self.assertEqual({d['theta_inc_deg'] for d in records}, {angle})
                            self.assertEqual(len(records), 6)
                        else:
                            self.assertEqual(len(records), 12)
                            self.assertNotIn('sample_diagnostics_scope', meta)
        self.assertEqual(grim.incidence_suffixes([-1.25, 0]), {-1.25: 'inc_m1p25', 0.: 'inc_0'})
        for angles in ([1., 1.], [np.nan], []):
            with self.assertRaises(ValueError):
                grim.incidence_suffixes(angles)

    def test_compact_diagnostic_order_matches_legacy_rows(self):
        result = self.results[0]
        legacy = json.loads(grim._solver_metadata_json(result))['sample_diagnostics']
        with TemporaryDirectory() as tmp:
            outputs = grim.export_result_to_grim(result, str(Path(tmp)/'compact.grim'), format_version=2)
            for angle, path in zip(sorted(self.angles), outputs):
                expected = [row for row in legacy if row['theta_inc_deg'] == angle]
                with np.load(path, allow_pickle=False) as data:
                    record = json.loads(str(data['solver_metadata_json']))
                    self.assertEqual(record['sample_diagnostics'], expected)

    def test_staging_failure_keeps_old_outputs(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/'old.grim'
            files = grim.export_result_to_grim(self.results[0], str(root))
            originals = {Path(p): Path(p).read_bytes() for p in files}
            original = grim._save_grim_npz

            def fail_second(payload, path, **kwargs):
                if 'cut000001' in path:
                    raise OSError('injected write failure')
                return original(payload, path, **kwargs)

            with patch.object(grim, '_save_grim_npz', side_effect=fail_second), self.assertRaises(OSError):
                grim.export_result_to_grim(self.results[1], str(root))
            self.assertEqual({p: p.read_bytes() for p in Path(tmp).iterdir()}, originals)

    def test_recovery_reuses_verified_cuts_and_rebuilds_damaged_frequency(self):
        with TemporaryDirectory() as tmp, patch.dict('os.environ', GHOST_GRIM_FORMAT_VERSION='2'):
            args = dict(geometry_snapshot=self.snapshot, material_base_dir=self.directory,
                        frequencies_ghz=[4., 5.], incidence_angles_deg=self.angles,
                        observation_angles_deg=[62., 0., 18.])
            run = RecoveryRun.create(tmp, args, {}, 'double', False)
            output = [str(Path(tmp)/f'o{i}.grim') for i in range(2)]
            run.save(4., self.results[0])
            partial = run.result()
            self.assertTrue(partial['metadata']['partial_result'])
            export_run(partial, output)
            run.save(5., self.results[1])
            complete = run.result()
            with patch.object(RecoveryRun, 'load', side_effect=AssertionError('unexpected rebuild')):
                export_run(complete, output, source_path='final.geo', history='final')
            saved = []
            for angle, path in zip(sorted(self.angles), output):
                with np.load(path, allow_pickle=False) as data:
                    np.testing.assert_array_equal(data['frequencies'], [4., 5.])
                    self.assertEqual(str(data['history']), f'final | theta_inc_deg={angle!r}')
                    self.assertEqual(str(data['source_path']), 'final.geo')
                    records = json.loads(str(data['solver_metadata_json']))['sample_diagnostics']
                    self.assertEqual(len(records), 12)
                    self.assertEqual({r['theta_inc_deg'] for r in records}, {angle})
                    self.assertEqual({r['frequency_ghz'] for r in records}, {4., 5.})
                    saved.append(data['rcs_complex'])
            next((run.directory/'completed').glob('*.grim')).write_bytes(b'invalid')
            with patch.object(RecoveryRun, 'load', autospec=True, side_effect=RecoveryRun.load) as rebuild:
                export_run(complete, output, history='recovered')
                self.assertEqual(rebuild.call_count, 1)
            for expected, path in zip(saved, output):
                with np.load(path, allow_pickle=False) as data:
                    np.testing.assert_array_equal(data['rcs_complex'], expected)
            with patch.dict('os.environ', GHOST_GRIM_FORMAT_VERSION='1'):
                export_run(complete, output)
                for path in output:
                    with np.load(path, allow_pickle=False) as data:
                        meta = json.loads(str(data['solver_metadata_json']))
                        self.assertEqual(len(meta['sample_diagnostics']), 24)
                        self.assertNotIn('sample_diagnostics_scope', meta)
                        self.assertIn('rcs_amp_real', data)
            run.store._path(4.).write_bytes(b'invalid')
            with self.assertRaises(IOError):
                export_run(complete, output)


class CircularGeometry(unittest.TestCase):
    def test_clockwise_loop_and_chord_deviation(self):
        from ghost_backend.twod.curves import circular_arc_pairs
        pairs = circular_arc_pairs(2., center=(3., 0.), sweep_deg=-360., max_sagitta=1e-4)
        self.assertLess(pairs[0]['y2'], 0.)
        self.assertEqual((pairs[-1]['x2'], pairs[-1]['y2']), (5., 0.))
        for pair in pairs:
            x = (pair['x1']+pair['x2'])/2 - 3.
            y = (pair['y1']+pair['y2'])/2
            self.assertLessEqual(2.-np.hypot(x, y), 1e-4)
        with self.assertRaises(ValueError):
            circular_arc_pairs(2., max_sagitta=1e-30)
        with self.assertRaises(ValueError):
            circular_arc_pairs(2., segments=2)
