"""The search for the highest reflection inside the tolerances, and the pages that use it."""
import itertools
import os
import unittest
from dataclasses import replace
from unittest.mock import patch

import numpy as np

from ibc import design_search, robust_design
from ibc.compute import (INCH_TO_M, ConstantMaterial, LayerConfig, LoadedLayer, MaterialTable, UncertaintyConfig,
                         build_uncertainty_scales, compute_angle_metrics_many)
from ibc.design_search import InverseSearchRequest, MixSearchRequest, run_inverse_search, run_mix_search
from ibc.inverse_grid import DesignGrid
from ibc.robust_design import bound_scenarios, load_design
from ibc.tolerance_analysis import PreparedStudy, parameters_from_layers
from ibc.ui_options import (INVERSE_SCORE_ROBUST, INVERSE_SCORE_WHOLE_BAND, MIX_PERFORMANCE_SPEC_BY_LABEL,
                            MIX_SCORE_MODE_OPTIONS)
from ibc.uncertainty import impedance_envelope
from ibc.worst_case import SCATTERED, LayerBox, Scattering, SharedBox, highest, highest_of_grid

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from ibc.ui import ImpedanceGui
except ImportError:
    ImpedanceGui = None

ON = UncertaintyConfig(True, 10, 5, 5)


def bulk(millimeters, eps, mu=1):
    return LoadedLayer(millimeters / 1000, False, 0.0, ConstantMaterial(complex(eps), complex(mu)), None)


def sheet(resistance):
    return LoadedLayer(0.0, False, 0.0, None, None, True, resistance)


# At 10 GHz the fixed tolerance cases show about -11 and -10 dB. Thickness, epsilon
# and mu all 4 to 8 % high make the layers half a wave thick: nearly all is reflected.
HALF_WAVE = {'dielectric': ([sheet(377), bulk(6.6472828825, 1 - 0.001j), bulk(4.1545518016, 64 - 0.064j)], -0.5431),
             'magnetic': ([sheet(377), bulk(66.4728288248, 0.01, 4)], 0.0)}


def fixed_cases(layers, frequency, angle, pol, metric='metal_loss_db', config=ON):
    return np.array([compute_angle_metrics_many([frequency], angle, layers, pol, *scales)[metric][0]
                     for scales in build_uncertainty_scales(config)])


class Search(unittest.TestCase):
    def test_finds_at_least_what_a_dense_grid_shows(self):
        rng = np.random.default_rng(4)
        dense = np.array(list(itertools.product(np.linspace(-1, 1, 17), np.linspace(-1, 1, 7), np.linspace(-1, 1, 7))))
        short = []
        for index in range(24):
            layers = []
            for _layer in range(rng.integers(1, 5)):
                if rng.random() < 0.5:
                    layers.append(sheet(float(rng.uniform(50, 1500))))
                layers.append(bulk(rng.uniform(0.5, 9), rng.uniform(1, 16) - 1j*rng.uniform(0.001, 1),
                                   rng.uniform(1, 2) - 1j*rng.uniform(0, 0.4)))
            frequency, angle, pol = float(rng.uniform(4, 16)), float(rng.choice([0, 30, 70])), ('te', 'tm')[index % 2]
            box = SharedBox([frequency], layers, ON)
            for metric in SCATTERED:
                evaluate = Scattering([frequency], [angle], pol, box, metric)
                [value], positions = highest(evaluate, [0], box.starts)
                short.append(evaluate(np.array([0]), dense[:, None]).max() - value)
                # The value is one that the pages compute for a stack inside the tolerances.
                [scales] = box.scales(positions)
                self.assertTrue(np.all(np.abs(scales - 1) <= np.array([0.10, 0.05, 0.05]) + 1e-12))
                found, cases = (compute_angle_metrics_many([frequency], angle, layers, pol, *scales)[metric][0],
                                fixed_cases(layers, frequency, angle, pol, metric))
                if metric.endswith('absorption_db'):
                    np.testing.assert_allclose(10**(found/10), 1 - 10**(value/10), atol=1e-9)
                    self.assertLessEqual(found, cases.min() + 1e-9)
                else:
                    self.assertAlmostEqual(found, value, places=9)
                    self.assertGreaterEqual(found, cases.max() - 1e-9)
        self.assertLess(max(short), 0.1)

    def test_only_the_tolerances_in_use_move(self):
        layers, _peak = HALF_WAVE['dielectric']
        for config in (UncertaintyConfig(True, 10, 0, 0), UncertaintyConfig(True, 0, 5, 5)):
            box = SharedBox([10.0], layers, config)
            [scales] = box.scales(highest(Scattering([10.0], [0.0], 'te', box), [0], box.starts)[1])
            for scale, percent in zip(scales, (config.thickness_pct, config.eps_pct, config.mu_pct)):
                self.assertLessEqual(abs(scale - 1), percent/100 + 1e-12)

    def test_zero_tolerances_leave_the_nominal_stack(self):
        layers, _peak = HALF_WAVE['dielectric']
        zero = UncertaintyConfig(True, 0, 0, 0)
        [nominal] = fixed_cases(layers, 10.0, 0.0, 'te', config=zero)
        np.testing.assert_allclose(impedance_envelope([10.0], layers, 'pec', zero)['reflection_bounds'], nominal)

    def test_the_whole_grid_has_the_highest_of_its_points(self):
        frequencies, angles = [8.0 + 0.25*i for i in range(17)], [0.0, 20.0, 40.0, 60.0]
        layers = [sheet(300), bulk(7, 1.1 - 0.002j), sheet(500), bulk(3, 4 - 0.1j)]
        for pol in ('te', 'tm'):
            box = SharedBox(frequencies, layers, ON)
            evaluate = Scattering(frequencies, angles, pol, box)
            value, point, position = highest_of_grid(evaluate, box.starts)
            self.assertAlmostEqual(value, highest(evaluate, range(68), box.starts)[0].max(), delta=0.001)
            angle, row = divmod(point, 17)
            found = compute_angle_metrics_many([frequencies[row]], angles[angle], layers, pol, *box.scales(position))
            self.assertAlmostEqual(found['metal_loss_db'][0], value, places=9)

    def test_long_conducting_stacks_stay_finite(self):
        layers = [layer for _pair in range(30) for layer in (sheet(1.0), bulk(0.5, 5 - 2000j))]
        box = SharedBox([10.0], layers, ON)
        for metric in SCATTERED:
            self.assertTrue(np.isfinite(highest(Scattering([10.0], [30.0], 'te', box, metric), [0], box.starts)[0]).all())


class Pages(unittest.TestCase):
    def test_impedance_shows_a_peak_between_the_cases(self):
        for name, (layers, peak) in HALF_WAVE.items():
            with self.subTest(name):
                self.assertLess(fixed_cases(layers, 10.0, 0.0, 'te').max(), -10)
                envelope = impedance_envelope([10.0], layers, 'pec', ON)
                low, high = (values[0] for values in envelope['reflection_bounds'])
                self.assertGreater(high, peak - 0.01)
                self.assertLess(low, -10)

    @unittest.skipIf(ImpedanceGui is None, 'PySide6 is not installed')
    def test_off_angle_shows_a_peak_between_the_cases(self):
        gui = ImpedanceGui.__new__(ImpedanceGui)
        for name, (layers, peak) in HALF_WAVE.items():
            with self.subTest(name), patch.object(ImpedanceGui, '_summarize_angle_run', return_value=''):
                _out, low, high, _summary = gui._compute_angle_mode(layers, ON, [0.0, 5.0], [9.5, 10.0], 'te')
                self.assertGreater(high['metal_loss_db'][1, 0], peak - 0.01)
                # Every metric is computed at the stack that reflects most.
                np.testing.assert_allclose(10**(low['metal_absorption_db']/10), 1 - 10**(high['metal_loss_db']/10), atol=1e-9)


def layer(inches, eps, mu=1, **tolerances):
    eps, mu = complex(eps), complex(mu)
    return LayerConfig(inches, False, '', '', 0.0, material_source='constant', inv_t_min_in=inches, inv_t_max_in=inches,
                       inv_t_accuracy_in=0.01, constant_eps_real=eps.real, constant_eps_imag=eps.imag,
                       constant_mu_real=mu.real, constant_mu_imag=mu.imag,
                       tolerances={key: {'bound': bound} for key, bound in tolerances.items()})


def sheet_layer(low, high=None, step=10.0, **tolerances):
    return LayerConfig(0.0, False, '', '', 0.0, is_sheet=True, sheet_resistance=low, inv_rs_min=low,
                       inv_rs_max=high or low, inv_rs_accuracy=step,
                       tolerances={key: {'bound': bound} for key, bound in tolerances.items()})


BOUNDS = dict(thickness=5, eps_real=5, eps_imag=10)
# Ten separate tolerances: the analyzed cases reach -11.26 dB, the tolerances -9.45 dB.
PER_LAYER = [sheet_layer(540.0, sheet_resistance=10), layer(0.09, 2.6 - 0.05j, **BOUNDS),
             layer(0.09, 1.1 - 0.002j, **BOUNDS), layer(0.14, 17 - 0.3j, **BOUNDS)]
OFF = UncertaintyConfig(False, 0, 0, 0)


def inverse(layers, uncertainty, mode, frequencies, angles=(0.0,), pol='te', top_n=5, stop=lambda: False,
            checkpoint=None):
    request = InverseSearchRequest(layers, list(frequencies), list(angles), pol, uncertainty, mode, checkpoint,
                                   DesignGrid(layers), top_n, 'test', angles[0], angles[-1], -10.0, None)
    (candidates, message, _frequencies, samples), completed = run_inverse_search(
        request, stop_requested=stop, progress=lambda *_: None)
    return candidates, message, samples, completed


class Decisions(unittest.TestCase):
    def verify(self, layers, candidates, uncertainty, frequencies, **options):
        setup = dict(samples=16, seed=1, repeats=2, levels=1)
        return robust_design.verify_candidates(layers, candidates, frequencies, [0.0], 'te', uncertainty, -10.0,
                                               setup, continuous=False, **options)['candidates']

    def test_per_layer_design_that_fails_between_the_cases(self):
        layers, params = load_design(PER_LAYER), parameters_from_layers(PER_LAYER)
        cases = bound_scenarios(64, len(params), 12345)
        study = PreparedStudy(layers, [10.0], [0.0], ('te',), params)
        sampled = max(study.response(case).max() for case in cases)
        self.assertLess(sampled, -11)
        box = LayerBox(study, cases)
        [value], [position] = highest(Scattering([10.0], [0.0], 'te', box), [0], box.starts)
        self.assertAlmostEqual(study.response(position).max(), value, places=9)
        self.assertGreater(value, -9.5)

        [candidate], message, _samples, completed = inverse(PER_LAYER, OFF, INVERSE_SCORE_ROBUST, [10.0])
        self.assertAlmostEqual(completed['score_rows'][0], sampled + 10, places=9)
        self.assertAlmostEqual(candidate.score_db, value + 10, places=9)
        self.assertAlmostEqual(completed['worst_reflection'][0].max(), value, places=9)
        self.assertIn('Passing designs at the fixed tolerance cases: 1 / 1', message)
        [row] = self.verify(PER_LAYER, [candidate], OFF, [10.0])
        self.assertAlmostEqual(row['worst_margin_db'], -10 - value, delta=0.02)
        self.assertIsNone(row['worst_condition']['case_index'])
        self.assertAlmostEqual(study.response(row['worst_condition']['deviations_or_scales']).max(),
                               -10 - row['worst_margin_db'], places=9)

    def test_shared_tolerances_of_a_design(self):
        half_wave = [sheet_layer(377.0), layer(6.6472828825/25.4, 1 - 0.001j), layer(4.1545518016/25.4, 64 - 0.064j)]
        [candidate], _message, _samples, completed = inverse(half_wave, ON, INVERSE_SCORE_WHOLE_BAND, [10.0])
        self.assertLess(completed['score_rows'][0], -0.9)
        self.assertGreater(candidate.score_db, 9.4)
        [row] = self.verify(half_wave, [candidate], ON, [10.0])
        self.assertAlmostEqual(row['worst_margin_db'], -candidate.score_db, delta=0.05)

    def test_listed_designs_are_ranked_by_the_search(self):
        stack = [replace(spec) for spec in PER_LAYER]
        stack[1].inv_t_min_in, stack[1].inv_t_max_in, stack[1].inv_t_accuracy_in = 0.07, 0.11, 0.02
        stack[3].inv_t_min_in, stack[3].inv_t_max_in = 0.13, 0.16
        angles = [0.0, 30.0]
        listed, message, samples, completed = inverse(stack, OFF, INVERSE_SCORE_ROBUST, [10.0], angles, top_n=3)
        gaps = [candidate.score_db for candidate in listed]
        self.assertEqual(gaps, sorted(gaps))
        for candidate, sampled, worst in zip(listed, samples, completed['worst_reflection']):
            self.assertAlmostEqual(candidate.score_db, worst.max() + 10, places=9)
            self.assertTrue(np.all(worst >= np.reshape(sampled, (-1, 2)).max(axis=0) - 1e-9))
        # They are the best of all designs. The fixed cases alone pick another one.
        every_design, *_rest = inverse(stack, OFF, INVERSE_SCORE_ROBUST, [10.0], angles, top_n=12)
        np.testing.assert_allclose(gaps, [candidate.score_db for candidate in every_design[:3]], atol=0.001)
        by_cases, _resistances = DesignGrid(stack).design(int(np.argmin(completed['score_rows'][::5])))
        self.assertNotEqual(by_cases, listed[0].thickness_in)
        self.assertGreater(gaps[0], min(completed['score_rows'][::5]) + 0.3)
        self.assertNotIn('The limit was reached', message)
        with patch.object(design_search, 'SEARCHED_DESIGNS', 3):
            _listed, message, *_rest = inverse(stack, OFF, INVERSE_SCORE_ROBUST, [10.0], angles, top_n=3)
        self.assertIn('3 most promising designs searched', message)
        self.assertIn('The limit was reached', message)

    def test_best_design_is_listed_however_few_are_kept(self):
        """The search from the peaks of the grid alone puts another design first, 0.9 dB worse."""
        stack = [sheet_layer(2465.7, sheet_resistance=5), layer(4.7805/25.4, 1.05 - 0.021j, thickness=5, eps_real=10),
                 sheet_layer(478.9, sheet_resistance=10),
                 layer(4.4137/25.4, 1.1 - 0.022j, thickness=2, eps_real=2, eps_imag=10),
                 sheet_layer(144.6, 197.3, 25.5, sheet_resistance=20), layer(2.3116/25.4, 4.4 - 0.088j, thickness=2)]
        thickness = stack[3].thickness_in
        stack[3].inv_t_min_in, stack[3].inv_t_max_in, stack[3].inv_t_accuracy_in = (
            0.93*thickness, 1.071*thickness, 0.07*thickness)
        grid = stack, OFF, INVERSE_SCORE_ROBUST, [10.911, 12.275, 13.639, 15.003, 16.367], [0.0, 5.0], 'tm'
        every_design, *_rest = inverse(*grid, top_n=9)
        for kept in (1, 3):
            listed, *_rest = inverse(*grid, top_n=kept)
            self.assertEqual([(c.score_db, c.thickness_in, c.sheet_resistance_ohm) for c in listed],
                             [(c.score_db, c.thickness_in, c.sheet_resistance_ohm) for c in every_design[:kept]])

    def test_verification_agrees_with_the_listed_gap(self):
        """Twelve tolerances: the peaks of the analyzed cases alone lead to -15.3 dB, a pass."""
        stack = [sheet_layer(628.2, sheet_resistance=10), layer(4.924/25.4, 1.05 - 0.021j, thickness=2, eps_real=2),
                 sheet_layer(276.9, sheet_resistance=20), layer(3.438/25.4, 2.2 - 0.044j, thickness=10, eps_real=5),
                 sheet_layer(166.4, sheet_resistance=5), layer(3.079/25.4, 3 - 0.006j, thickness=5, eps_real=2),
                 sheet_layer(512.1, sheet_resistance=5), layer(2.565/25.4, 3, thickness=2, eps_real=10)]
        frequencies = [12.4091, 13.9602, 15.5113, 17.0625, 18.6136]
        [candidate], *_rest = inverse(stack, OFF, INVERSE_SCORE_ROBUST, frequencies, [0.0, 5.0])
        self.assertAlmostEqual(candidate.score_db, -4.77, delta=0.02)
        [row] = robust_design.verify_candidates(stack, [candidate], frequencies, [0.0, 5.0], 'te', OFF, -15.0, None,
                                                continuous=False)['candidates']
        for level in row['refinement_history']:
            self.assertAlmostEqual(level['worst_reflection_db'], candidate.score_db - 10, delta=0.02)
        self.assertLess(row['worst_margin_db'], -0.2)

    def test_a_finer_level_keeps_what_a_coarser_one_found(self):
        [candidate], *_rest = inverse(PER_LAYER, OFF, INVERSE_SCORE_ROBUST, [10.0])
        found, search = [], robust_design.search_worst
        with patch.object(robust_design, 'search_worst',
                          side_effect=lambda *args: found.append(search(*args) if not found else (-np.inf, None)) or found[-1]):
            [row] = self.verify(PER_LAYER, [candidate], OFF, [10.0])
        self.assertEqual(len(found), 2)
        self.assertEqual([level['worst_reflection_db'] for level in row['refinement_history']], [found[0][0]]*2)
        self.assertEqual(row['worst_margin_db'], -10 - found[0][0])
        self.assertEqual(row['worst_condition']['level'], 0)

    def test_stop_during_the_search_and_resume(self):
        stop = []
        with patch.object(design_search, 'highest_of_grid', side_effect=lambda *args: stop.append(1) or highest_of_grid(*args)):
            listed, message, samples, completed = inverse(PER_LAYER, OFF, INVERSE_SCORE_ROBUST, [10.0],
                                                          stop=lambda: bool(stop))
        self.assertEqual((len(listed), samples, completed['worst_reflection']), (1, [], []))
        self.assertFalse(completed['plots_complete'])
        self.assertEqual(listed[0].score_db, completed['score_rows'][0])
        self.assertIn('Tolerance search and comparison plots unfinished', message)
        [resumed], _message, _samples, after = inverse(PER_LAYER, OFF, INVERSE_SCORE_ROBUST, [10.0], checkpoint=completed)
        self.assertTrue(after['plots_complete'])
        self.assertGreater(resumed.score_db, listed[0].score_db + 1.5)

    def test_material_mix_lists_the_searched_worst_case(self):
        """One recipe at one frequency whose worst case lies between the fixed ones, for every kind of target."""
        shown = {'metal_loss_db': (5.4 - 0.25j, 2.9 - 0.48j, 0.56), 'metal_absorption_db': (2.7 - 0.46j, 2.8 - 0.43j, 0.96),
                 'air_loss_db': (4.4 - 0.04j, 2.1 - 0.18j, 0.87)}
        specs = {spec['metric_key']: spec for spec in MIX_PERFORMANCE_SPEC_BY_LABEL.values()}
        for metric, spec in specs.items():
            eps, mu, inches = shown.get(metric, (6 - 0.3j, 1.5 - 0.1j, 0.4))
            table = MaterialTable([9.0, 10.0], [eps]*2, [mu]*2)
            with self.subTest(metric):
                request = MixSearchRequest(
                    uncertainty_cfg=ON, comp_snapshot=[dict(file=name, parts=1.0, density=0.0) for name in 'ab'],
                    target_freqs=[10.0], rule_norm='bruggeman', property_mode=False, performance_mode=True, target=None,
                    thickness_in=inches, score_mode=MIX_SCORE_MODE_OPTIONS[0], search_seed=1,
                    performance_config={**spec, 'target': spec['default_target'], 'angles': [0.0], 'wave_pol': 'te'},
                    lower=[0.5, 0.5], upper=[0.5, 0.5], max_evals=1, top_n=1, refine=False)
                [candidate], _plots, _message = run_mix_search(request, read_table=lambda _path: table)
                slab = [LoadedLayer(inches*INCH_TO_M, False, 0.0, ConstantMaterial(eps, mu), None)]
                values = fixed_cases(slab, 10.0, 0.0, 'te', metric)
                if spec['unit'] == '%':
                    values = 100*10**(values/10)
                sign = 1 if spec['direction'] == 'at_most' else -1
                extra = candidate.worst_mean_db - max(sign*(values - spec['default_target']))
                self.assertEqual(candidate.score_db, candidate.worst_mean_db)
                self.assertGreater(extra, {'metal_loss_db': 0.7, 'metal_absorption_db': 0.05, 'air_loss_db': 0.8}.get(metric, -1e-9))


if __name__ == '__main__':
    unittest.main()
