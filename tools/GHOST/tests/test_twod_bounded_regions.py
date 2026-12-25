"""Second solve of radomes and layered bodies with the reversed potential in their bounded regions."""
import os
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from ghost_backend.execution.errors import ConditionLimitError
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.quality import solver_report_text
from ghost_backend.runs.setup import DEFAULT_QUALITY
from ghost_backend.twod.formulations.combined_regions import couplings
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studies'/'bounded_regions'))
import campaign
import series

FLAG = 'GHOST_2D_COATING_POTENTIAL'
ANGLES = [0., 40., 95.]
# A false resonance of the standard potential in the hole of a lossy ring: J_0(ka) + i J_0'(ka) = 0.
ZERO, HOLE = 18.79891168-2.16301098j, .05
RING, CORE = [(.056, (ZERO/3)**2, 1), (HOLE, 1, 1)], .02
FREQUENCY = 3*series.C0/(2*np.pi*HOLE)


def solve(layers, core, f, mode='', certified=False, sides=128, density=12, limit=1e6, **options):
    settings = dict(dict(basis_order=1, assembly_threads=1, blas_threads=1, mesh_strategy='global', factorization='dense'), **options)
    messages = []
    with patch.dict(os.environ, {FLAG: mode}), execution_scope(settings, limit_blas=True):
        result = (solve_monostatic_rcs_2d_certified if certified else solve_monostatic_rcs_2d)(
            campaign.drawing(layers, core, sides, density), [f], ANGLES, geometry_units='meters', material_base_dir='.',
            progress_callback=lambda done, total, message: messages.append(message),
            quality_thresholds=dict(DEFAULT_QUALITY, condition_est_max=limit),
            **({} if certified else dict(compute_condition_number=True, strict_quality_gate=True)))
    if certified:
        fields = campaign.amplitudes(result)
    else:
        fields = np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in result['samples']]).reshape(-1, 2).T
    return fields, result['metadata'], messages


def standard_only():
    return patch('ghost_backend.twod.coating_retry.solve_with_retry', lambda solve, progress=None: solve())


def layout(**changes):
    """Air | layer 1 | layer 2 with metal inside, each contour three panels."""
    layer = lambda **more: dict(dict(k=4-.1j, eps=4-.1j, mu=1., has_incident=False), **more)
    regions = {0: dict(k=1., eps=1., mu=1., has_incident=True), 1: layer(**changes), 2: layer(k=2., eps=4.)}
    faces = [dict(r_m=-1, r_p=2, robin_alpha_elements=np.zeros(9), eids=range(3)),
             dict(r_m=1, r_p=0, eids=range(3, 6)), dict(r_m=1, r_p=2, eids=range(6, 9))]
    return dict(ifaces=faces, region_ifaces={0: [1], 1: [1, 2], 2: [0, 2]}, region_props=regions)


def mesh(open_contour=False):
    nodes = [(i+3*c, (i+1) % 3+3*c) for c in range(3) for i in range(3)]
    if open_contour:
        nodes[8] = (8, 9)
    return SimpleNamespace(elements=[SimpleNamespace(node_ids=n) for n in nodes])


class SignTests(unittest.TestCase):
    def signs(self, mode, data, shape):
        with patch.dict(os.environ, {FLAG: mode}):
            return {key: value*1j*data['region_props'][key[1]]['k'] for key, value in couplings(shape, data).items()}

    def test_only_bounded_regions_change_and_all_their_contours(self):
        usual, turned = self.signs('standard', layout(), mesh()), self.signs('reversed', data := layout(), mesh())
        self.assertEqual(set(usual), {(1, 0), (1, 1), (2, 1), (0, 2), (2, 2)})
        for key in usual:
            self.assertAlmostEqual(turned[key], usual[key] if key[1] == 0 else -usual[key])
        self.assertTrue(data['reversed_potential'])

    def test_which_bodies_get_a_second_solve(self):
        def second(data, shape):
            self.signs('standard', data, shape)
            return data.get('second_potential')
        self.assertEqual(second(layout(), mesh()), 'reversed')
        self.assertEqual(second(layout(k=2., eps=4.), mesh()), 'reversed')
        # gain, a plasma, an open contour: some region would stay without its uniqueness
        for changes in (dict(k=4+.1j, eps=4+.1j), dict(k=-2j, eps=-4.), dict(mu=-1.), dict(k=complex(np.nan, 0))):
            with self.subTest(changes=changes):
                self.assertIsNone(second(layout(**changes), mesh()))
                turned = self.signs('reversed', data := layout(**changes), mesh())
                self.assertNotIn('reversed_potential', data)
                np.testing.assert_equal(turned, self.signs('standard', layout(**changes), mesh()))
        self.assertIsNone(second(layout(), mesh(open_contour=True)))
        for mode in ('core', 'absorbing', 'reversed'):
            self.signs(mode, data := layout(), mesh())
            self.assertNotIn('second_potential', data)


class SecondSolveTests(unittest.TestCase):
    def test_false_resonance_in_a_hole_is_refused_and_solved_again(self):
        with standard_only(), self.assertRaisesRegex(ConditionLimitError, 'condition_est_max'):
            solve(RING, CORE, FREQUENCY)
        values, info, messages = solve(RING, CORE, FREQUENCY)
        self.assertLess(series.error(values, RING, CORE, FREQUENCY).max(), 1e-3)
        self.assertLess(info['condition_est_max'], 1e5)
        self.assertTrue(info['reversed_potential_used'])
        self.assertIn('condition_est_max', info['reversed_potential_retry'])
        self.assertEqual(sum('reversed potential' in m for m in messages), 1)
        self.assertIn('no false resonance', solver_report_text(info))
        explicit, meta, _ = solve(RING, CORE, FREQUENCY, 'reversed')
        np.testing.assert_array_equal(values, explicit)
        self.assertNotIn('reversed_potential_retry', meta)
        with patch.dict(os.environ, {'GHOST_HMATRIX_MIN_UNKNOWNS': '1'}):
            compressed, meta, _ = solve(RING, CORE, FREQUENCY, factorization='compressed')
        self.assertIn('reversed_potential_retry', meta)
        np.testing.assert_allclose(compressed, values, atol=1e-8*abs(values).max(), rtol=0)

    def test_a_result_of_the_usual_potential_stays(self):
        layers, f = [(.05, 3.2-.03j, 1), (.045, 1, 1)], 3.
        with standard_only():
            before, _, _ = solve(layers, .02, f)
        after, info, _ = solve(layers, .02, f)
        np.testing.assert_array_equal(before, after)
        self.assertNotIn('reversed_potential_used', info)

    def test_adaptive_run_changes_the_potential_after_the_first_refused_mesh(self):
        layers, core, f = [(.06, 3.2-.03j, 1), (.0516, 1.1, 1)], .02, 10.
        options = dict(certified=True, mesh_strategy='adaptive', sides=52, density=20)
        with standard_only():
            usual, info, _ = solve(layers, core, f, limit=1e12, **options)
        limit = info['condition_est_max']/2
        values, info, messages = solve(layers, core, f, limit=limit, **options)
        self.assertTrue(info['mesh_convergence_certified'])
        self.assertTrue(info['adaptive_mesh']['used'])
        self.assertLess(info['condition_est_max'], limit)
        self.assertLess(abs(values-usual).max(), 1e-3*abs(usual).max())
        turned = next(i for i, m in enumerate(messages) if 'reversed potential' in m)
        self.assertEqual([m for m in messages[:turned] if m.startswith('Adaptive')], ['Adaptive mesh: quadratic candidate'])

    def test_a_real_resonance_stays_refused(self):
        # A whispering-gallery mode of a lossless ring around metal. 1/condition falls to zero
        # like |f - f0| at the resonance of the mesh, which two values beside it locate.
        layers, core = [(.05, 12., 1), (.03, 1, 1)], .015
        f, width = min(campaign.resonances(layers, core, 1., 5., 8, True), key=lambda r: r[1])
        self.assertLess(width, 1e-5)

        def inverse(at):
            """1/condition of the standard and of the reversed potential."""
            found = []
            with standard_only():
                for mode in ('standard', 'reversed'):
                    try:
                        found.append(1/solve(layers, core, at, mode, sides=96)[1]['condition_est_max'])
                    except ConditionLimitError as refused:
                        found.append(1/float(str(refused).split('condition_est_max=')[1].split()[0]))
            return found
        step = 1e-3*f
        for _ in range(3):
            left, right = inverse(f-step)[1], inverse(f+step)[1]
            f, step = f-step+2*step*left/(left+right), step/20
        usual, turned = (1/v for v in inverse(f))
        self.assertGreater(min(usual, turned), 1e6)
        with self.assertRaisesRegex(ConditionLimitError, 'The reversed potential gave no result either: .*condition_est_max'):
            solve(layers, core, f, sides=96)


if __name__ == '__main__':
    unittest.main()
