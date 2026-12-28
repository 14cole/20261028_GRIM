"""Thickness and tolerance studies: fast paths against stack-by-stack answers."""
from dataclasses import replace
import unittest
from unittest.mock import patch

import numpy as np

from ibc import inverse_kernel, tolerance_analysis
from ibc.compute import (INCH_TO_M, ConstantMaterial, LayerConfig, LoadedLayer,
                         compute_angle_metrics_many)
from ibc.thickness_envelopes import case_thicknesses, run_thickness_envelopes
from ibc.tolerance_config import DEFAULT_SPEC, StopToleranceAnalysis

SETUP = dict(f_start='4', f_stop='14', f_step='1', a_start='0', a_stop='50', a_step='25',
             polarization='Both', target='-3')


def bulk(eps, mu=1, inches=0.03, count=1, step=0.01, start=0.02, tolerances=None):
    eps, mu = complex(eps), complex(mu)
    limits = dict(inv_t_min_in=start, inv_t_max_in=start + step*(count - 1), inv_t_accuracy_in=step) if count > 1 else {}
    return LayerConfig(inches, False, '', '', 0.0, material_source='constant',
                       constant_eps_real=eps.real, constant_eps_imag=eps.imag,
                       constant_mu_real=mu.real, constant_mu_imag=mu.imag,
                       tolerances=tolerances or {}, **limits)


def sheet(ohms=250.0, tolerances=None):
    return LayerConfig(0.0, False, '', '', 0.0, is_sheet=True, sheet_resistance=ohms, tolerances=tolerances or {})


def load(configs, thicknesses=None):
    loaded = []
    for i, c in enumerate(configs):
        if c.is_sheet:
            loaded.append(LoadedLayer(0.0, False, 0.0, None, None, is_sheet=True, sheet_resistance=c.sheet_resistance))
        else:
            material = ConstantMaterial(complex(c.constant_eps_real, c.constant_eps_imag),
                                        complex(c.constant_mu_real, c.constant_mu_imag))
            inches = c.thickness_in if thicknesses is None else thicknesses[i]
            loaded.append(LoadedLayer(inches * INCH_TO_M, False, 0.0, material, None))
    return loaded


def direct(result, configs, thicknesses):
    """Every operating point of one stack from the complete solver."""
    layers = load(configs, thicknesses)
    return np.array([[compute_angle_metrics_many(result['frequencies_ghz'], angle, layers, pol)['metal_loss_db']
                      for angle in result['angles_deg']] for pol in result['polarizations']])


STACK = [bulk(2.5 - 0.05j, count=4), sheet(), bulk(7 - 2j, count=3), bulk(4 - 0.4j, 1.7 - 0.6j, count=5)]


class ThicknessEnvelopes(unittest.TestCase):
    def check(self, configs, setup=SETUP, **options):
        progress = []
        result = run_thickness_envelopes(load(configs), configs, setup,
                                         progress=lambda *step: progress.append(step), **options)
        for panel in result['panels']:
            cases = np.array([direct(result, configs, case_thicknesses(result, panel, i))
                              for i in range(panel['cases'])])
            np.testing.assert_allclose(panel['min_db'], cases.min(axis=0), atol=1e-9)
            np.testing.assert_allclose(panel['max_db'], cases.max(axis=0), atol=1e-9)
            for key in ('min', 'max'):
                at_witness = np.take_along_axis(cases, panel[key + '_case_index'][None], axis=0)[0]
                np.testing.assert_allclose(at_witness, panel[key + '_db'], atol=1e-9)
            peaks = cases.reshape(panel['cases'], -1).max(axis=1)
            self.assertEqual(panel['passing_cases'], int((peaks <= result['target_db']).sum()))
            self.assertAlmostEqual(panel['best_stack']['worst_reflection_db'], peaks.min(), places=9)
            self.assertAlmostEqual(panel['worst_stack']['worst_reflection_db'], peaks.max(), places=9)
            for name in ('best_stack', 'worst_stack'):
                stack = panel[name]
                self.assertEqual(stack['thicknesses_in'], case_thicknesses(result, panel, stack['case_index']))
                np.testing.assert_allclose(stack['reflection_db'], cases[stack['case_index']], atol=1e-9)
        self.assertEqual(progress[-1][:2], (result['evaluated'], result['workload']['evaluations']))
        self.assertEqual(result['evaluated'], result['workload']['evaluations'])
        return result

    def test_nominal_on_the_grid(self):
        self.check(STACK)

    def test_nominal_off_the_grid(self):
        self.check([bulk(2.5 - 0.05j, inches=0.0275, count=4), bulk(7 - 2j, inches=0.026, count=3)])

    def test_blocks_smaller_than_a_layer_give_the_same_study(self):
        whole = self.check(STACK)
        with patch.object(inverse_kernel, 'BLOCK_SAMPLES', 40):
            split = self.check(STACK)
        for a, b in zip(whole['panels'], split['panels']):
            np.testing.assert_array_equal(a['min_case_index'], b['min_case_index'])
            np.testing.assert_array_equal(a['max_case_index'], b['max_case_index'])

    def test_layer_details_match_the_full_solver(self):
        configs = [bulk(2.5 - 0.05j, count=3), bulk(7 - 2j, count=2)]
        result = self.check(configs, retain_layer_metrics=True)
        panel = result['panels'][0]
        for case, thickness in enumerate(panel['thickness_values_in']):
            layers = load(configs, [thickness, configs[1].thickness_in])
            expected = compute_angle_metrics_many(result['frequencies_ghz'], 25.0, layers, 'tm')
            for key, values in panel['metrics'].items():
                np.testing.assert_allclose(values[case, 1, 1], expected[key], atol=1e-9, err_msg=key)

    def test_stop_discards_the_study(self):
        calls = []

        def stop():
            calls.append(None)
            return len(calls) > 30
        with self.assertRaises(StopToleranceAnalysis):
            run_thickness_envelopes(load(STACK), STACK, SETUP, stop_requested=stop)


class PreparedStudy(unittest.TestCase):
    """Repeated deviations of one stack against stacks built from scratch."""

    def test_deviations_match_the_full_solver(self):
        spec = lambda bound, units='%': dict(DEFAULT_SPEC, bound=bound, units=units)
        configs = [bulk(2.5 - 0.05j, tolerances={'thickness': spec(5.0), 'eps_real': spec(0.2, 'Absolute')}),
                   sheet(tolerances={'sheet_resistance': spec(10.0)}),
                   bulk(4 - 0.4j, 1.7 - 0.6j, tolerances={'mu_imag': spec(5.0)})]
        freqs, angles, pols = [4.0, 9.0, 14.0], [0.0, 50.0], ['te', 'tm']
        parameters = tolerance_analysis.parameters_from_layers(configs)
        cases = [np.zeros(4), *next(tolerance_analysis.sampled_deviations(parameters, 16, 7))]
        for cache in (tolerance_analysis.WAVE_CACHE_BYTES, 0):
            with patch.object(tolerance_analysis, 'WAVE_CACHE_BYTES', cache):
                study = tolerance_analysis.PreparedStudy(load(configs), freqs, angles, pols, parameters)
                for d in cases:
                    varied = [replace(configs[0], thickness_in=0.03*(1 + 0.05*d[0]), constant_eps_real=2.5 + 0.2*d[1]),
                              replace(configs[1], sheet_resistance=250.0*(1 + 0.1*d[2])),
                              replace(configs[2], constant_mu_imag=-0.6 + 0.6*0.05*d[3])]
                    expected = [[compute_angle_metrics_many(freqs, angle, load(varied), pol)['metal_loss_db']
                                 for angle in angles] for pol in pols]
                    np.testing.assert_allclose(study.response(d), expected, atol=1e-10)
        self.assertGreater(np.abs(cases[1]).max(), 0.01)


if __name__ == '__main__':
    unittest.main()
