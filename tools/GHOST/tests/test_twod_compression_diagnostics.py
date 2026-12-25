"""Signalling and opt-in accuracy checks for hierarchical assembly."""
import os
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.compressed import hmatrix as hm
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from scripts.benchmark_twod_asymmetric import geometry


class DiagnosticChecks(unittest.TestCase):
    def test_tight_fit_is_specific_to_coated_conductors(self):
        def system(left, right, incident=False):
            return SimpleNamespace(layout=dict(
                ifaces=[dict(r_m=left, r_p=right)],
                region_props={max(left, right):dict(has_incident=incident)}))
        with patch.dict(os.environ, GHOST_HMATRIX_COATING_ACCURACY='standard'):
            self.assertEqual(hm.fit_tolerance(system(-1, 1)), 1.e-12)
        with patch.dict(os.environ, GHOST_HMATRIX_COATING_ACCURACY='tight'):
            for src in (system(-1, 3), system(1, -1)):
                self.assertEqual(hm.fit_tolerance(src), 1.e-13)
            for src in (system(-1, 0), system(0, 1), system(2, -1, True), SimpleNamespace()):
                self.assertEqual(hm.fit_tolerance(src), hm.TOLERANCE)
        with patch.dict(os.environ, GHOST_HMATRIX_COATING_ACCURACY='bad'):
            with self.assertRaisesRegex(ValueError, 'COATING_ACCURACY'):
                hm.fit_tolerance(system(-1, 3))

    def test_fallback_is_visible_without_invalidating_accepted_values(self):
        text = '''Title: Free sheet
Segment: card 1
properties: 1 12 10 0 0
-0.05 0 0.05 0
IBCS_Resistances:
10 constant 120 -35 0 0
Dielectrics:
'''
        def run(backend):
            opts = dict(factorization=backend, assembly_threads=1, blas_threads=1, basis_order=1)
            with execution_scope(opts, limit_blas=True):
                return solve_monostatic_rcs_2d(build_geometry_snapshot(*parse_geometry(text)),
                    [1.], [18., 71.], geometry_units='meters', strict_quality_gate=True)
        ref = run('dense')
        with patch.dict(os.environ, GHOST_2D_FMM='0', GHOST_HMATRIX_MIN_UNKNOWNS='1'):
            with patch.object(hm.HMatrixOperator, '_validate',
                              side_effect=hm.HMatrixRejected('test rejection')):
                with self.assertWarnsRegex(RuntimeWarning, 'tiled compression.*test rejection'):
                    result = run('compressed')
        meta = result['metadata']
        self.assertEqual(meta['linear_backend'], 'cpu_compressed')
        self.assertTrue(meta['quality_gate']['passed'])
        self.assertTrue(any('test rejection' in msg for msg in meta['information']))
        for channel in ('HH', 'VV'):
            def data(run):
                return [complex(x['rcs_amp_real'], x['rcs_amp_imag'])
                        for x in run['co_solved_samples'][channel]]
            np.testing.assert_allclose(data(result), data(ref), atol=1.e-12, rtol=1.e-11)

    def test_review_body_is_asymmetric_and_clockwise(self):
        s, _, f, units = geometry('blob34')
        self.assertEqual((f, units), (34., 'meters'))
        pts = np.array([[a['x1'], a['y1']] for a in s['segments'][0]['point_pairs']])
        self.assertEqual(pts.shape, (900, 2))
        self.assertLess(np.sum(np.linalg.det(np.stack([pts, np.roll(pts,-1,axis=0)],axis=1))), 0)
        center = pts.mean(axis=0)
        centered = pts - center
        _, axes = np.linalg.eigh(centered.T @ centered)
        self.assertTrue(np.all(abs(np.mean((centered @ axes)**3, axis=0)) > 1.e-5))
