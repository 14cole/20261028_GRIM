"""Polarization pairing for explicit auto and the normal Dense selection."""
import os
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.execution import dense_memory, options
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod import solver
from ghost_backend.twod.assembly import session


BODY = '''Title: asymmetric PEC quadrilateral, 272 panels
Segment: left 2
properties: 2 66 0 0 0
-0.04 -0.02 -0.05 0.03
Segment: top 2
properties: 2 71 0 0 0
-0.05 0.03 0.06 0.04
Segment: right 2
properties: 2 67 0 0 0
0.06 0.04 0.05 -0.03
Segment: base 2
properties: 2 68 0 0 0
0.05 -0.03 -0.04 -0.02
IBCS_Resistances:

Dielectrics:
'''


class TestLegacyAutoPairing(unittest.TestCase):
    def test_public_solve_pairs_the_selected_factor(self):
        snapshot = build_geometry_snapshot(*parse_geometry(BODY))
        reference = None
        for threshold, mode in [(0, 'dense'), (0, 'auto'), (0, 'automatic'), (1, 'auto'), (1, 'dense')]:
            with self.subTest(threshold=threshold, mode=mode):
                settings = dict(options.EFFICIENT_DEFAULTS, factorization=mode, ram_budget_gib=2.,
                                mesh_strategy='global', mesh_grading=False, basis_order=1)
                with patch.dict(os.environ, GHOST_HIERARCHICAL_MIN_UNKNOWNS=str(threshold)), \
                        patch.object(solver, '_solve_memory_limit_gb', return_value=2.), \
                        options.cpu_allocation_scope(1), options.execution_scope(settings, limit_blas=True), \
                        linear_precision('double'):
                    result = solver.solve_monostatic_rcs_2d_survey(geometry_snapshot=snapshot,
                        frequencies_ghz=[2.], elevations_deg=[0., 29., 84., 136., 179.], geometry_units='meters')
                meta = result['metadata']
                estimates = meta['experimental_cpu']['memory_estimates']
                paired, = [e for e in estimates if e.get('method') == 'paired_polarization_assembly']
                reused, = [e for e in estimates if e.get('method') == 'reused_dense_matrix_admission']
                self.assertEqual(paired['partner_matrix_bytes'], 16*272**2)
                self.assertEqual(reused['resident_matrix_bytes'], paired['partner_matrix_bytes'])
                self.assertLessEqual(paired['total_peak_gib'], paired['admission_limit_gib'])
                self.assertEqual(meta['cpu_factorization_requested'], 'dense' if mode == 'automatic' else mode)
                fields = []
                for channel in ('VV', 'HH'):
                    factors = meta['hierarchical_factors'][channel]
                    self.assertEqual(bool(factors), threshold == 1)
                    if factors:
                        self.assertGreater(factors[0]['low_rank_blocks'], 0)
                    fields.append([complex(row['rcs_amp_real'], row['rcs_amp_imag'])
                                   for row in result['co_solved_samples'][channel]])
                if reference is None:
                    reference = fields
                np.testing.assert_allclose(fields, reference, rtol=1e-10, atol=1e-12)

    def test_disk_and_exact_memory_cutoff(self):
        n = 64
        owner = session.AssemblySession()
        owner.copolarized = True
        for storage, extra_bytes, expected in [('memory', 0, True), ('memory', -1, False), ('disk', 0, False)]:
            with self.subTest(storage=storage, extra=extra_bytes), \
                    options.execution_scope({'factorization': 'auto', 'dense_residual_storage': storage}), \
                    patch.object(solver, '_solve_memory_limit_gb', return_value=2.), \
                    patch.object(dense_memory, 'scratch_available', return_value=(True, None)), \
                    session._SESSION.override(owner):
                plan = dense_memory.forecast(n, 8, 8, assembly=64*2**20, solve=64*2**20, extra=0, eligible=True)
                self.assertEqual(plan['residual_storage'], storage)
                phases = dict(plan['phase_bytes'])
                peak, partner = plan['peak_bytes'], plan['matrix_bytes']
                limit = (peak + partner + extra_bytes)/2**30
                with patch.object(dense_memory, 'current', return_value=plan):
                    allowed = session.plan_paired_assembly('TE', 'multi_region', n, peak/2**30, limit)
                self.assertEqual(allowed, expected)
                charge = partner if expected else 0
                self.assertEqual(plan['partner_matrix_bytes'], charge)
                self.assertEqual(plan['peak_bytes'], peak + charge)
                self.assertEqual(plan['phase_bytes'], {k: v + charge for k, v in phases.items()})
