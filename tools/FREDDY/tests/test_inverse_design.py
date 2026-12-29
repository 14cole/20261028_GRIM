"""Inverse-design block kernel, requirement round-off and verification workload."""
from array import array
import unittest
from unittest.mock import patch

import numpy as np

from ibc import inverse_kernel, robust_design, tolerance_analysis
from ibc.compute import (INCH_TO_M, ConstantMaterial, InverseCandidate, LayerConfig, LoadedLayer,
                         UncertaintyConfig, build_uncertainty_scales, compute_metal_loss_db_many)
from ibc.design_search import InverseSearchRequest, run_inverse_search
from ibc.inverse_grid import DesignGrid
from ibc.mix_analysis import mix_performance_gap
from ibc.requirements import requirement_gap
from ibc.robust_config import validate_robust_setup
from ibc.ui_options import (INVERSE_SCORE_MODE_OPTIONS, INVERSE_SCORE_ROBUST,
                            INVERSE_SCORE_WHOLE_BAND, INVERSE_SCORE_YIELD)

OFF = UncertaintyConfig(False, 0, 0, 0)
FREQUENCIES = [4.0, 7.0, 10.0, 13.0]


def bulk(eps, mu=1, count=1, step=0.01, tolerances=None):
    eps, mu = complex(eps), complex(mu)
    return LayerConfig(
        0.02, False, '', '', 0.0, material_source='constant',
        inv_t_min_in=0.02, inv_t_max_in=0.02 + step*(count - 1), inv_t_accuracy_in=step,
        constant_eps_real=eps.real, constant_eps_imag=eps.imag,
        constant_mu_real=mu.real, constant_mu_imag=mu.imag, tolerances=tolerances or {})


def sheet(count=1):
    return LayerConfig(0.0, False, '', '', 0.0, is_sheet=True, sheet_resistance=200.0,
                       inv_rs_min=200.0, inv_rs_max=200.0 + 100*(count - 1), inv_rs_accuracy=100.0)


STACK = [sheet(3), bulk(2.2 - 0.02j, count=4), bulk(6 - 2j), sheet(), bulk(4 - 0.5j, 1.6 - 0.6j, count=5)]


def request(layers, pol='both', uncertainty=OFF, mode=INVERSE_SCORE_WHOLE_BAND, target=-10.0,
            checkpoint=None, setup=None):
    return InverseSearchRequest(layers, FREQUENCIES, [0.0, 50.0], pol, uncertainty, mode, checkpoint,
                                DesignGrid(layers), 5, 'test', 0.0, 50.0, target, setup)


def search(req, stop_requested=lambda: False, progress=lambda *_: None):
    result, completed = run_inverse_search(req, stop_requested=stop_requested, progress=progress)
    return result, completed, np.array(completed['score_rows']).reshape(-1, 5)


def design_by_design(req):
    """Score rows of the whole grid from the ordinary solver, one stack at a time."""
    def loaded(layer, thickness, resistance):
        if layer.is_sheet:
            return LoadedLayer(0.0, False, 0.0, None, None, is_sheet=True, sheet_resistance=resistance)
        return LoadedLayer(thickness*INCH_TO_M, False, 0.0, ConstantMaterial(
            complex(layer.constant_eps_real, layer.constant_eps_imag),
            complex(layer.constant_mu_real, layer.constant_mu_imag)), None)
    scales = build_uncertainty_scales(req.uncertainty_cfg)
    pols = ('te', 'tm') if req.wave_pol == 'both' else (req.wave_pol,)
    rows = []
    for index in range(req.grid.total):
        layers = [loaded(*values) for values in zip(req.layer_snapshot, *req.grid.design(index))]
        loss = np.array([[compute_metal_loss_db_many(req.target_freqs, angle, layers, pol, thickness_scale=t,
                                                     eps_scale=e, mu_scale=m) for pol in pols
                          for angle in req.target_angles] for t, e, m in scales])
        means = loss.mean(axis=(1, 2))
        score = (loss.max() - req.requirement_db if req.score_mode == INVERSE_SCORE_WHOLE_BAND else
                 means.max() if 'worst' in req.score_mode.lower() else means.mean())
        rows.append([score, means[scales.index((1.0, 1.0, 1.0))], means.max(), means.mean(), means.min()])
    return np.array(rows)


class BlockKernel(unittest.TestCase):
    def test_every_objective_matches_design_by_design_scoring(self):
        for mode in INVERSE_SCORE_MODE_OPTIONS[:3]:
            for pol in ('te', 'both'):
                for uncertainty in (OFF, UncertaintyConfig(True, 5, 3, 4)):
                    with self.subTest(mode=mode, pol=pol, uncertainty=uncertainty.enabled):
                        req = request(STACK, pol, uncertainty, mode)
                        result, _, rows = search(req)
                        expected = design_by_design(req)
                        self.assertEqual(len(rows), 3*4*5)
                        np.testing.assert_allclose(rows, expected, rtol=0, atol=1e-10)
                        best = np.argsort(expected[:, 0], kind='stable')[:5]
                        self.assertEqual([(c.thickness_in, c.sheet_resistance_ohm) for c in result[0]],
                                         [req.grid.design(int(i)) for i in best])

    def test_block_size_and_starting_design_do_not_change_scores(self):
        _, _, expected = search(request(STACK))
        for size in (1, 2, 3, 7, 20, 41, 10_000):
            with patch.object(inverse_kernel, 'BLOCK_SAMPLES', size*len(FREQUENCIES)):
                _, _, rows = search(request(STACK))
                np.testing.assert_allclose(rows, expected, rtol=0, atol=1e-10)
                for start in (1, 19, 20, 47, 59):
                    _, completed, _ = search(request(STACK))
                    checkpoint = dict(completed, next_index=start,
                                      score_rows=array('d', completed['score_rows'][:5*start]))
                    _, _, resumed = search(request(STACK, checkpoint=checkpoint))
                    np.testing.assert_allclose(resumed, expected, rtol=0, atol=1e-10)

    def test_stop_keeps_whole_designs_and_resumes(self):
        reached = []
        with patch.object(inverse_kernel, 'BLOCK_SAMPLES', 7*len(FREQUENCIES)):
            _, partial, rows = search(request(STACK), stop_requested=lambda: bool(reached) and reached[-1] >= 20,
                                      progress=lambda index, _total, _phase: reached.append(index))
            self.assertTrue(20 <= partial['next_index'] < 60)
            self.assertEqual(len(rows), partial['next_index'])
            _, completed, rows = search(request(STACK, checkpoint=partial))
        self.assertEqual(completed['next_index'], 60)
        np.testing.assert_allclose(rows, search(request(STACK))[2], rtol=0, atol=1e-10)

    def test_quarter_wave_resonance_is_finite(self):
        quarter = 299792458.0/(4*10e9*2)/0.0254
        layer = LayerConfig(quarter, False, '', '', 0.0, material_source='constant', constant_eps_real=4.0)
        _, _, rows = search(request([layer]))
        self.assertAlmostEqual(rows[0, 0], 10.0, places=9)


    def test_layers_that_cancel_are_refused_and_decaying_ones_are_not(self):
        with self.assertRaisesRegex(ValueError, "cancel each other's decay"):
            search(request([sheet(2), bulk(-1, count=3, step=2.0), bulk(1, -1, count=3, step=2.0)]))
        for layers in ([sheet(2), bulk(-1, count=3, step=0.1), bulk(1, -1, count=3, step=0.1)],
                       [bulk(-3, count=3, step=2.0), sheet(2), bulk(-2 - 0.001j, count=2, step=2.0)]):
            np.testing.assert_allclose(search(request(layers))[2], design_by_design(request(layers)), rtol=0, atol=1e-9)


class LongStacks(unittest.TestCase):
    def test_many_conductive_layers_match_the_cascade_solver(self):
        for name, repeated in (('sheet', LayerConfig(0.0, False, '', '', 0.0, is_sheet=True, sheet_resistance=1.0)),
                               ('foil', bulk(1 - 1e8j))):
            for pairs in (1, 2, 60, 400):  # 400 pairs overflowed without rescaling
                with self.subTest(name, pairs=pairs):
                    layers = [bulk(4 - 0.1j, count=3), *[repeated, bulk(3 - 0.05j)]*pairs]
                    _, _, rows = search(request(layers))
                    expected = design_by_design(request(layers))
                    np.testing.assert_allclose(rows, expected, rtol=0, atol=1e-9)


class RequirementRoundOff(unittest.TestCase):
    """A lossless PEC-backed stack reflects 0 dB, plus or minus rounding."""
    TOLERANCES = {'thickness': {'bound': 5.0}, 'eps_real': {'bound': 5.0}}

    def test_gap(self):
        self.assertEqual(str(requirement_gap(0.0, 1e-13)), '0.0')
        self.assertEqual(str(requirement_gap(0.0, 0.0)), '0.0')
        self.assertEqual(requirement_gap(-10.0, -9.5), 0.5)
        self.assertEqual(requirement_gap(-10.0, -10.5), -0.5)

    def test_mix_gap_directions(self):
        self.assertEqual(mix_performance_gap([-12.0, -9.0], {'direction': 'at_most', 'target': -10.0}), 1.0)
        self.assertEqual(mix_performance_gap([95.0, 88.0], {'direction': 'at_least', 'target': 90.0}), 2.0)
        self.assertEqual(mix_performance_gap([90.0 - 1e-13], {'direction': 'at_least', 'target': 90.0}), 0.0)

    def test_every_inverse_objective_passes_the_lossless_limit(self):
        layers = [bulk(3, count=3, tolerances=self.TOLERANCES), bulk(7, tolerances=self.TOLERANCES)]
        for mode in (INVERSE_SCORE_WHOLE_BAND, INVERSE_SCORE_ROBUST, INVERSE_SCORE_YIELD):
            _, _, rows = search(request(layers, mode=mode, target=0.0, setup={'samples': 16}))
            self.assertEqual(rows[:, 0].tolist(), [0.0]*3, mode)

    def test_verification_passes_the_lossless_limit(self):
        layers = [bulk(3, tolerances=self.TOLERANCES)]
        candidate = InverseCandidate(0, 0, 0, 0, 0, [0.02], [''], [0.0])
        report = robust_design.verify_candidates(
            layers, [candidate], FREQUENCIES, [0.0, 50.0], 'both', OFF, 0.0,
            dict(samples=16, seed=1, repeats=2, levels=1))
        self.assertEqual(report['candidates'][0]['worst_margin_db'], 0.0)
        self.assertEqual(report['candidates'][0]['yield_estimate']['mean_pass_pct'], 100.0)


class VerificationWorkload(unittest.TestCase):
    SETUP = dict(samples=16, seed=1, repeats=3, levels=2)

    def verify(self, layers, uncertainty, candidates=2, **options):
        candidate = InverseCandidate(0, 0, 0, 0, 0, [c.thickness_in for c in layers],
                                     ['']*len(layers), [c.sheet_resistance for c in layers])
        return robust_design.verify_candidates(layers, [candidate]*candidates, FREQUENCIES, [0.0, 50.0],
                                               'both', uncertainty, -10.0, self.SETUP, **options)

    def test_estimate_equals_the_samples_computed(self):
        bounds = {'thickness': {'bound': 5.0}, 'eps_real': {'bound': 5.0}}
        real = robust_design.compute_metal_loss_db_many
        for name, layers, uncertainty in (
                ('disabled', [bulk(3 - 0.2j)], OFF),
                ('zero', [bulk(3 - 0.2j)], UncertaintyConfig(True, 0, 0, 0)),
                ('shared', [bulk(3 - 0.2j)], UncertaintyConfig(True, 5, 5, 0)),
                ('per layer', [bulk(3 - 0.2j, tolerances=bounds), sheet()], OFF)):
            for continuous in (True, False):
                with self.subTest(name=name, continuous=continuous):
                    computed = []

                    def counted(frequencies, *args, **kwargs):
                        computed.append(len(frequencies))
                        return real(frequencies, *args, **kwargs)

                    # Per-layer trials are solved by PreparedStudy, scale cases here.
                    with patch.object(robust_design, 'compute_metal_loss_db_many', counted), \
                            patch.object(tolerance_analysis, 'compute_metal_loss_db_many', counted):
                        self.verify(layers, uncertainty, continuous=continuous)
                    params = robust_design.parameters_from_layers(layers) if name == 'per layer' else []
                    setup = validate_robust_setup(self.SETUP)
                    plan = robust_design.verification_plan(setup, params, uncertainty, FREQUENCIES,
                                                           [0.0, 50.0], continuous, 2)
                    self.assertEqual(sum(computed), robust_design.verification_points(plan, setup, params, 2, 2))
                    if name in ('disabled', 'zero'):
                        self.assertEqual([len(cases) for _f, _a, cases in plan], [1, 1, 1])

    def test_no_seed_repeats_the_samples_that_ranked_the_candidates(self):
        for seed in (0, 38, 39, 40, 41, 42, 43, 2**32 - 3, 2**32 - 1):
            for ranking in (None, 0, 42):
                setup = validate_robust_setup(dict(self.SETUP, seed=seed))
                support, repeats = robust_design.verification_seeds(setup, ranking)
                self.assertEqual(len(repeats), 3)
                self.assertEqual(len({support, *repeats}), 4)
                self.assertNotIn(ranking, {support, *repeats})
        layers = [bulk(3 - 0.2j, tolerances={'thickness': {'bound': 5.0}})]
        report = self.verify(layers, OFF, candidates=1, ranking_seed=3)
        self.assertEqual((report['support_seed'], report['yield_seeds']), (2, [4, 5, 6]))

    def test_limit_applies_before_any_response(self):
        with patch.object(robust_design, 'MAX_VERIFICATION_POINTS', 100), \
                patch.object(tolerance_analysis, 'compute_metal_loss_db_many', side_effect=AssertionError), \
                patch.object(robust_design, 'compute_metal_loss_db_many', side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, 'the limit is 100'):
                self.verify([bulk(3 - 0.2j)], OFF)


if __name__ == '__main__':
    unittest.main()
