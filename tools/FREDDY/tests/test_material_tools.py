"""Causality check, dispersion fits, S-parameter extraction and the sign flip."""
import math
import os
import tempfile
import unittest
from pathlib import Path

import numpy as np

from ibc.compute import INCH_TO_M, ConstantMaterial, LoadedLayer, compute_angle_metrics_many
from ibc.io import read_material_table, write_material_table
from ibc.material_dispersion import (BORDERLINE, CONSISTENT, DEBYE, INCONSISTENT, LORENTZ, MU, UNDECIDED, check_causality,
                                     fit_dispersion, fitted_table)
from ibc.s_parameters import SampleSetup, SParameters, extract, read_s_parameters, sample_response
from ibc.table_conversion import ColumnMapping, TableOptions, converted_rows, export_table

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PySide6.QtWidgets import QApplication
    from ibc.converter_dialog import FileConverterDialog
except ImportError:
    QApplication = None

F = np.linspace(2, 18, 161)
RNG = np.random.default_rng(8)
MATERIALS = Path(__file__).resolve().parents[1] / 'materials'


def debye(f, strength, relaxation):
    return strength/(1 + 1j*f/relaxation)


def lorentz(f, strength, resonance, width):
    return strength*resonance**2/(resonance**2 - f*f + 1j*f*width)


def noisy(z, size):
    return z*(1 + size*(RNG.normal(size=z.size) + 1j*RNG.normal(size=z.size))/math.sqrt(2))


class Causality(unittest.TestCase):
    def test_causal_materials_pass_wherever_their_loss_is(self):
        cases = {'in band': 3 + debye(F, 7, 8), 'loss below the band': 2 + debye(F, 50, 0.05),
                 'loss above the band': 2 + debye(F, 3, 400), 'resonance': 2.5 + lorentz(F, 1.5, 9, 1.2),
                 'resonance at the edge': 2.5 + lorentz(F, 1.5, 18.3, 0.6), 'conductor': 4 - 90j/F,
                 'plasma': 3 - 400/(F*F - 2j*F), 'constant': np.full(161, 4 + 0j)}
        for name, z in cases.items():
            with self.subTest(name):
                check = check_causality(F, z)
                self.assertEqual(check.verdict, CONSISTENT)
                self.assertLess(check.worst[0], 0.005)

    def test_expected_real_part_matches_the_model(self):
        z = 3 + debye(F, 7, 8)
        np.testing.assert_allclose(check_causality(F, z).expected_real, z.real, rtol=1e-5)

    def test_measurement_noise_is_tolerated(self):
        self.assertEqual(check_causality(F, noisy(3 + debye(F, 7, 8), 0.01)).verdict, CONSISTENT)

    def test_impossible_data_are_reported(self):
        z, r = 3 + debye(F, 7, 8), 2.5 + lorentz(F, 1.5, 9, 1.2)
        cases = {'loss too small': z.real + 0.3j*z.imag, 'loss too large': z.real + 3j*z.imag,
                 'real part reversed': z.real[::-1] + 1j*z.imag, 'resonance without loss': r.real + 0j,
                 'falling without loss': np.linspace(5, 4, 161) + 0j, 'less than vacuum': np.full(161, 0.5 + 0j)}
        for name, values in cases.items():
            with self.subTest(name):
                self.assertEqual(check_causality(F, values).verdict, INCONSISTENT)

    def test_one_bad_row_is_located(self):
        z = 3 + debye(F, 7, 8)
        z[80] *= 1.3
        check = check_causality(F, z)
        self.assertEqual(check.verdict, INCONSISTENT)
        self.assertEqual(check.worst[1], F[80])
        self.assertIn('rows near 10 GHz', check.text())

    def test_undersampled_resonance_is_borderline(self):
        self.assertEqual(check_causality(F, 3 + lorentz(F, 0.3, 7, 0.15)).verdict, BORDERLINE)

    def test_coarse_table_is_not_called_impossible(self):
        f = np.linspace(2, 18, 9)
        check = check_causality(f, 2.5 + lorentz(f, 1.5, 9, 0.5))
        self.assertGreater(check.rms, 0.05)
        self.assertEqual(check.verdict, UNDECIDED)
        self.assertIn('Use a finer step', check.text())
        self.assertNotIn('does not fit', check.text())
        self.assertNotIn('e+', check.text())

    def test_a_large_value_elsewhere_does_not_hide_a_coarse_step(self):
        f = np.geomspace(0.1, 20, 60)
        check = check_causality(f, 2 + 400/(100 - f*f + 0.1j*f) - 40/(f*f - 0.05j*f))
        self.assertEqual(check.verdict, UNDECIDED)
        self.assertIn('cannot tell', check.text())

    def test_long_files_use_every_loss_row(self):
        f = np.linspace(2, 18, 6001)
        check = check_causality(f, 2.5 + lorentz(f, 0.5, 9, 0.02))
        self.assertLessEqual(check.freq_ghz.size, 2200)
        self.assertEqual(check.verdict, CONSISTENT)

    def test_one_bad_row_of_a_long_file_is_located(self):
        f = np.linspace(1, 2, 6001)
        for row in (1000, 2999, 3001, 5000):
            z = np.full(f.size, 3 + 0j)
            z[row] = 12
            check = check_causality(f, z)
            self.assertEqual(check.verdict, INCONSISTENT)
            self.assertEqual(check.worst[1], f[row])
            self.assertLess(check.rms, 0.02)

    def test_too_few_rows(self):
        with self.assertRaisesRegex(ValueError, 'At least 5'):
            check_causality([1, 2, 3], [2, 2, 2])


class Fits(unittest.TestCase):
    def test_bundled_presets_give_their_documented_parameters(self):
        for name, eps, mu in (('demo_low_loss', (2.1, 0.1, 20), None), ('demo_high_permittivity', (8, 2, 30), None),
                              ('demo_lossy_dielectric', (3, 7, 8), None),
                              ('demo_magnetic_loss', (2.5, 1.5, 12), (1, 2, 6))):
            table = read_material_table(MATERIALS / f'{name}.csv')
            for values, expected, options in ((table.eps_r, eps, {}), (table.mu_r, mu, dict(quantity=MU))):
                with self.subTest(name=name, **options):
                    fit = fit_dispersion(table.freq_ghz, values, **options)
                    if expected is None:
                        self.assertEqual(fit.terms, ())
                        self.assertAlmostEqual(fit.constant, 1.0, places=9)
                        continue
                    self.assertEqual([t.kind for t in fit.terms], [DEBYE])
                    got = fit.constant, fit.terms[0].strength, fit.terms[0].frequency
                    np.testing.assert_allclose(got, expected, rtol=1e-6)

    def test_missed_loss_is_reported(self):
        z = 3*(1 - 0.002j*np.sqrt(F/10))
        fit = fit_dispersion(F, z)
        self.assertLess(fit.rms, 0.01)
        self.assertGreater(fit.loss_error, 0.5)
        self.assertIn('loss is fitted poorly', fit.text())
        better = fit_dispersion(F, z, count=2)
        self.assertLess(better.loss_error, 0.2)
        self.assertNotIn('fitted poorly', better.text())

    def test_several_terms_are_recovered(self):
        fit = fit_dispersion(F, 2.5 + debye(F, 6, 3) + lorentz(F, 0.7, 13, 2))
        self.assertEqual([t.kind for t in fit.terms], [DEBYE, LORENTZ])
        np.testing.assert_allclose([fit.constant, fit.terms[0].strength, fit.terms[0].frequency], [2.5, 6, 3],
                                   rtol=1e-6)
        np.testing.assert_allclose([fit.terms[1].strength, fit.terms[1].frequency, fit.terms[1].width],
                                   [0.7, 13, 2], rtol=1e-6)

    def test_noise_does_not_add_terms(self):
        fit = fit_dispersion(F, noisy(2.5 + lorentz(F, 1.5, 6, 1.2) + lorentz(F, 0.7, 13, 2), 0.02))
        self.assertEqual(len(fit.terms), 2)
        np.testing.assert_allclose([t.frequency for t in fit.terms], [6, 13], rtol=0.01)

    def test_conductivity(self):
        fit = fit_dispersion(F, 3 + debye(F, 2, 9) - 30j/F, conduction=True)
        self.assertAlmostEqual(fit.conductivity, 30*2*math.pi*1e9*8.8541878128e-12, places=4)

    def test_every_fit_is_passive_causal_and_loadable(self):
        """Even a fit to impossible data obeys the causality check."""
        wide = np.geomspace(0.5, 80, 300)
        eps = fit_dispersion(F, np.linspace(6, 4, 161) - 0.01j)
        mu = fit_dispersion(F, noisy(1 + lorentz(F, 2, 5, 4), 0.1), MU)
        for fit in (eps, mu):
            self.assertLessEqual(fit(wide).imag.max(), 0.0)
        self.assertEqual(check_causality(F, eps(F)).verdict, CONSISTENT)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'fit.csv'
            write_material_table(path, fitted_table(eps, mu, wide))
            np.testing.assert_allclose(read_material_table(path).eps_r, eps(wide), rtol=1e-12)

    def test_fixed_term_count_and_limits(self):
        z = 2.5 + lorentz(F, 1.5, 6, 1.2) + lorentz(F, 0.7, 13, 2)
        self.assertEqual(len(fit_dispersion(F, z, kind=LORENTZ, count=1).terms), 1)
        with self.assertRaisesRegex(ValueError, 'at most 3 terms'):
            fit_dispersion(F[:6], z[:6], kind=LORENTZ, count=4)


def solver_s_parameters(eps, mu, thickness, angles):
    """S11 and S21 magnitudes and S11 phase from FREDDY's own stack solver."""
    layer = [LoadedLayer(thickness, False, 0.0, ConstantMaterial(complex(eps), complex(mu)), None)]
    out = [compute_angle_metrics_many([f], a, layer, 'te') for f, a in zip(F_GUIDE, angles)]
    return (np.array([m['air_loss_db'][0] for m in out]), np.array([m['insertion_loss_db'][0] for m in out]))


F_GUIDE = np.linspace(8.2, 12.4, 43)
CUTOFF = 6.557


class SParameterExtraction(unittest.TestCase):
    def data(self, f, eps, mu, d, cutoff=0.0, gap1=0.0, gap2=0.0, noise=0.0):
        a, b = sample_response(f, eps*np.ones(f.size), mu*np.ones(f.size), d, cutoff)
        beta = 2*math.pi*1e9/299792458.0*np.sqrt(f*f - cutoff**2)

        def error():
            return noise*(RNG.normal(size=f.size) + 1j*RNG.normal(size=f.size))
        through = b*np.exp(-1j*beta*(gap1 + gap2))
        return SParameters(f, a*np.exp(-2j*beta*gap1) + error(), through + error(), through + error(),
                           a*np.exp(-2j*beta*gap2) + error())

    def test_forward_model_matches_the_stack_solver(self):
        """A TE10 guide equals a TE plane wave at the angle asin(cutoff/f)."""
        for eps, mu in ((4 - 0.3j, 1), (6 - 1j, 1.8 - 0.7j)):
            for cutoff, angles in ((0.0, np.zeros(43)), (CUTOFF, np.degrees(np.arcsin(CUTOFF/F_GUIDE)))):
                a, b = sample_response(F_GUIDE, eps, mu, 4e-3, cutoff)
                reflected, passed = solver_s_parameters(eps, mu, 4e-3, angles)
                np.testing.assert_allclose(20*np.log10(np.abs(a)), reflected, atol=1e-6)
                np.testing.assert_allclose(20*np.log10(np.abs(b)), passed, atol=1e-6)

    def test_exact_recovery_with_gaps_and_thick_samples(self):
        eps, mu = 3 + debye(F, 4, 8), 1 + debye(F, 1.5, 6)
        cases = (('thin', F, eps, mu, 1e-3, 0.0), ('thick', F, eps, mu, 1.2e-2, 0.0),
                 ('several waves', F, 2.6 - 0.02j, 1.1 - 0.01j, 7.7e-2, 0.0),
                 ('guide', F_GUIDE, 9 - 0.2j, 1.3 - 0.1j, 2.4e-2, CUTOFF))
        for name, f, e, m, d, cutoff in cases:
            with self.subTest(name):
                got = extract(self.data(f, e, m, d, cutoff, 3e-3, 7e-3), SampleSetup(d, 3e-3, 7e-3, cutoff))
                np.testing.assert_allclose(got.eps, e*np.ones(f.size), rtol=1e-6)
                np.testing.assert_allclose(got.mu, m*np.ones(f.size), rtol=1e-6)

    def test_samples_below_their_own_cutoff(self):
        """The field decays instead of traveling, so there is hardly any phase to count turns from."""
        f, cutoff = np.linspace(8, 12, 81), 6.5
        for eps, mu, d in ((0.1 - 0.01j, 1, 2e-3), (0.1 - 0.0001j, 1, 5e-3), (-2 - 0.1j, 1, 3e-3),
                           (0.05 - 0.02j, 1.5 - 0.1j, 4e-3)):
            with self.subTest(eps=eps):
                got = extract(self.data(f, eps, mu, d, cutoff), SampleSetup(d, cutoff_ghz=cutoff))
                np.testing.assert_allclose(got.eps, eps*np.ones(f.size), atol=1e-6)
                np.testing.assert_allclose(got.mu, mu*np.ones(f.size), atol=1e-6)
                self.assertFalse(any('gain' in note for note in got.notes))
        for _ in range(20):  # noise may turn a phase of almost zero positive
            noisy = self.data(f, 0.1 - 1e-5j, 1, 5e-3, cutoff, noise=0.003)
            self.assertEqual(extract(noisy, SampleSetup(5e-3, cutoff_ghz=cutoff)).branch, 0)
        wrong = extract(self.data(f, 0.1 - 0.01j, 1, 2e-3, cutoff), SampleSetup(2e-3, cutoff_ghz=cutoff, branch=1))
        self.assertTrue(any('passive sample cannot have' in note for note in wrong.notes))

    def test_unit_permeability_is_stable_at_a_half_wave(self):
        d, eps = 2e-2, 2.6 - 0.01j  # half waves near 4.6, 9.3 and 13.9 GHz
        data = self.data(F, eps, 1, d, noise=0.003)
        full = extract(data, SampleSetup(d))
        fixed = extract(data, SampleSetup(d, nonmagnetic=True))
        self.assertGreater(np.abs(full.eps - eps).max(), 0.1)
        self.assertLess(np.abs(fixed.eps - eps).max(), 0.05)
        self.assertTrue(any('half wave' in note for note in full.notes))
        # Noise may push the small loss below zero; no other warning belongs here.
        self.assertTrue(all('within the assumed S-parameter error' in note for note in fixed.notes), fixed.notes)

    def test_error_estimate_covers_the_actual_error(self):
        eps, d = 4 - 0.4j, 3e-3
        size = 0.005
        got = extract(self.data(F, eps, 1.5 - 0.2j, d, noise=size/math.sqrt(2)), SampleSetup(d, s_error=size))
        ratio = np.abs(got.eps - eps)/got.eps_error
        self.assertLess(np.percentile(ratio, 95), 2.0)
        self.assertGreater(np.median(ratio), 0.1)

    def test_time_convention(self):
        data = self.data(F, 4 - 0.4j, 1, 5e-3)
        other = SParameters(F, *(np.conj(x) for x in (data.s11, data.s21, data.s12, data.s22)))
        self.assertTrue(any('iωt' in note for note in extract(other, SampleSetup(5e-3)).notes))
        got = extract(other, SampleSetup(5e-3, conjugate=True))
        np.testing.assert_allclose(got.eps, 4 - 0.4j, rtol=1e-9)
        self.assertFalse(any('iωt' in note or 'gain' in note for note in got.notes))

    def test_resonant_absorber_has_a_rising_phase_and_is_extracted(self):
        f, d = np.linspace(8, 12, 81), 1e-3
        mu = 1 + lorentz(f, 0.8, 9, 2)
        data = self.data(f, 10 - 0.3j, mu, d)
        got = extract(data, SampleSetup(d))
        np.testing.assert_allclose(got.mu, mu, rtol=1e-9)
        self.assertTrue(any('phase through the sample rises' in note for note in got.notes))
        self.assertFalse(any('gain' in note for note in got.notes))
        wrong = extract(data, SampleSetup(d, conjugate=True))
        self.assertTrue(any('passive sample cannot have' in note for note in wrong.notes))

    def test_one_way_files_ignore_the_empty_columns(self):
        eps, d, zeros = 1.08 - 0.002j, 5e-3, np.zeros(F.size, complex)
        data = self.data(F, eps, 1, d)
        for s12, s22, named in ((zeros, zeros, 'S12 and S22 hold'), (zeros, data.s22, 'S12 holds only'),
                                (data.s12, zeros, 'S22 holds only')):
            got = extract(SParameters(F, data.s11, data.s21, s12, s22), SampleSetup(d))
            np.testing.assert_allclose(got.eps, eps, rtol=1e-6)
            self.assertEqual(len(got.notes), 1)
            self.assertIn(named, got.notes[0])
        uneven = extract(SParameters(F, data.s11, data.s21, 0.8*data.s21, data.s22), SampleSetup(d))
        self.assertTrue(any('S12 and S21 differ' in note for note in uneven.notes))

    def test_gain_is_reported_with_the_result(self):
        d, mu = 1.2e-2, 1 + lorentz(F, 2, 6, 2.5)
        data = self.data(F, 8 - 0.4j, mu, d)
        for branch, gain in ((1, True), (None, False)):
            got = extract(data, SampleSetup(d, branch=branch))
            self.assertEqual(any('passive sample cannot have' in note for note in got.notes), gain)
            self.assertEqual(np.allclose(got.mu, mu), not gain)
        noisy = extract(self.data(F, 2.2 - 0.0002j, 1, 4e-3, noise=0.002), SampleSetup(4e-3))
        self.assertTrue(any('within the assumed S-parameter error' in note for note in noisy.notes))

    def test_noise_from_row_to_row_does_not_decide_the_branch(self):
        """A lossy sample of 1.1 turns, which got branch 0 in one of eight measurements."""
        f, eps, d, rng = np.linspace(8.2, 12.4, 201), 15.2 - 3.62j, 9.16e-3, np.random.default_rng(1)
        one = np.ones(f.size)
        exact = sample_response(f, eps*one, one, d, CUTOFF)
        for _ in range(30):
            s11, s21 = (s + 0.007*(rng.normal(size=f.size) + 1j*rng.normal(size=f.size)) for s in exact)
            got = extract(SParameters(f, s11, s21), SampleSetup(d, cutoff_ghz=CUTOFF))
            self.assertEqual(got.branch, 1)
            self.assertLess(abs(np.median(got.eps*got.mu) - eps), 0.1*abs(eps))

    def test_the_branch_of_lossy_and_resonant_samples(self):
        """The delays alone chose a wrong branch for each of them."""
        f = np.linspace(12.4, 18, 201)
        guide = np.linspace(8.2, 12.4, 101)
        cases = (('dielectric relaxation', f, 2 + debye(f, 4, 10), 1, 2.8e-2, 0.0),
                 ('thinner', f, 4 + debye(f, 8, 10), 1, 2e-2, 0.0),
                 ('magnetic resonance', guide, 4 - 0.008j, 1 + lorentz(guide, 3, 14, 2), 3e-3, CUTOFF))
        for name, f, eps, mu, d, cutoff in cases:
            with self.subTest(name):
                got = extract(self.data(f, eps, mu, d, cutoff), SampleSetup(d, cutoff_ghz=cutoff))
                np.testing.assert_allclose(got.eps, eps*np.ones(f.size), rtol=1e-6)
                np.testing.assert_allclose(got.mu, mu*np.ones(f.size), rtol=1e-6)
                self.assertFalse(any('uncertain' in note for note in got.notes))

    def test_a_magnetic_sample_is_not_taken_for_a_nonmagnetic_one(self):
        """One branch less gives μ from 0.5 to 1.4, nearer to 1 but not equal to it."""
        falling, d = np.linspace(1, 0.85, F.size), 2e-2
        eps, mu = 18*falling - 3.6j, (2 - 0.04j)*falling
        got = extract(self.data(F, eps, mu, d), SampleSetup(d))
        np.testing.assert_allclose(got.eps, eps, rtol=1e-6)
        np.testing.assert_allclose(got.mu, mu, rtol=1e-6)

    def test_a_misplaced_sample_keeps_its_branch(self):
        """0.3 mm turn part of the loss into gain and take μ away from 1, but the delays still tell."""
        for eps, d in ((9 - 0.045j, 1e-2), (20 - 0.4j, 1.5e-2), (6 - 0.03j, 1.5e-2)):
            for gap1, gap2 in ((3e-4, -3e-4), (2e-4, -3e-4), (3e-4, 3e-4)):
                with self.subTest(eps=eps, gap1=gap1, gap2=gap2):
                    got = extract(self.data(F_GUIDE, eps, 1, d, CUTOFF, gap1, gap2), SampleSetup(d, cutoff_ghz=CUTOFF))
                    self.assertLess(abs(np.median(np.abs(got.eps*got.mu))/abs(eps) - 1), 0.1)

    def test_a_too_coarse_step_is_named_as_a_cause_of_a_rising_phase(self):
        for step, rising in ((1.0, True), (0.1, False)):
            f = np.arange(2, 18 + step/2, step)
            notes = extract(self.data(f, 2, 2, 0.125), SampleSetup(0.125)).notes
            self.assertEqual(any('the frequency step is too coarse' in note for note in notes), rising)

    def test_wrong_setups_are_pointed_out(self):
        shifted = extract(self.data(F, 4 - 0.4j, 1.5, 3e-3, gap1=2e-3), SampleSetup(3e-3))
        self.assertTrue(any('S11 and S22 differ' in note for note in shifted.notes))
        magnetic = extract(self.data(F, 4 - 0.4j, 2 - 0.5j, 3e-3), SampleSetup(3e-3, nonmagnetic=True))
        self.assertTrue(any('may be magnetic' in note for note in magnetic.notes))
        with self.assertRaisesRegex(ValueError, 'cutoff'):
            extract(self.data(F, 4, 1, 3e-3), SampleSetup(3e-3, cutoff_ghz=6.5))
        with self.assertRaisesRegex(ValueError, 'thickness'):
            SampleSetup(0.0)

    def test_saved_rows_are_passive_and_can_be_limited(self):
        d = 2e-2
        got = extract(self.data(F, 2.6 - 0.001j, 1, d, noise=0.003), SampleSetup(d))
        table, note = got.table(0.2)
        self.assertLess(len(table.freq_ghz), F.size)
        self.assertLessEqual(max(z.imag for z in table.eps_r + table.mu_r), 0.0)
        self.assertIn('showed gain', note)
        with self.assertRaisesRegex(ValueError, 'above the error limit'):
            got.table(1e-9)


class SParameterFiles(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        a, b = sample_response(F, 4 - 0.4j, 1.5 - 0.2j, 3e-3)
        self.values = dict(s11=a, s21=b, s12=b*0.99, s22=a*0.98)

    def write(self, name, text):
        path = self.folder / name
        path.write_text(text, encoding='utf-8')
        return path

    def check(self, path, names=('s11', 's21', 's12', 's22')):
        data = read_s_parameters(path)
        np.testing.assert_allclose(data.freq_ghz, F, rtol=1e-12)
        for name in names:
            np.testing.assert_allclose(getattr(data, name), self.values[name], atol=1e-9, err_msg=name)
        return data

    def rows(self, order, form, scale=1.0):
        pack = {'RI': lambda z: (z.real, z.imag), 'MA': lambda z: (abs(z), math.degrees(np.angle(z))),
                'DB': lambda z: (20*math.log10(abs(z)), math.degrees(np.angle(z)))}[form]
        return [' '.join(repr(float(x)) for x in (f*scale, *(v for n in order for v in pack(self.values[n][i]))))
                for i, f in enumerate(F)]

    def test_touchstone_formats(self):
        order = ('s11', 's21', 's12', 's22')
        for form, unit, scale in (('RI', 'Hz', 1e9), ('MA', 'GHz', 1), ('DB', 'MHz', 1e3)):
            text = f'! sample\n# {unit} S {form} R 50\n' + '\n'.join(r + ' ! note' for r in self.rows(order, form, scale))
            self.check(self.write(f'{form}.s2p', text))
        defaults = '\n'.join(self.rows(order, 'MA')) + '\n1.0 2 0.3 40 0.5\n'  # noise data follow
        self.check(self.write('defaults.S2P', defaults))

    def test_touchstone_version_2_column_order(self):
        rows = '\n'.join(self.rows(('s11', 's12', 's21', 's22'), 'RI'))
        self.check(self.write('v2.s2p', '[Version] 2.0\n# GHz S RI R 50\n[Number of Ports] 2\n'
                              f'[Two-Port Data Order] 12_21\n[Network Data]\n{rows}\n[End]\n'))

    def test_a_damaged_touchstone_file_is_refused(self):
        rows = self.rows(('s11', 's21', 's12', 's22'), 'RI')
        half = ' '.join(rows[1].split()[:5])  # as long as a row of noise data
        noise = f'{F[0]} 2 0.3 40 0.5'
        version_1 = '# GHz S RI R 50\n'
        header = f'[Version] 2.0\n{version_1}[Number of Ports] 2\n[Number of Frequencies] {{}}\n[Network Data]\n'
        version_2 = header.format(len(F))
        for name, lines in (('v1', [version_1, *rows, noise, noise]),
                            ('v2', [version_2, *rows, '[Noise Data]', noise, '[End]'])):
            self.check(self.write(f'{name}.s2p', '\n'.join(lines)))
        names = f'line 4 names {len(F)} frequencies, but the file holds {{}}\\.'
        for name, lines, message in (
                ('v1 row cut', [version_1, *rows[:2], half, *rows[2:]], 'line 5: expected 9 numbers .* found 5'),
                ('v2 row cut', [version_2, *rows[:2], half, *rows[2:], '[End]'], 'line 9: expected 9 numbers .* found 5'),
                ('v2 noise without its heading', [version_2, *rows, noise, '[End]'], 'expected 9 numbers .* found 5'),
                ('v2 end missing', [version_2, *rows[:-2]], names.format(len(F) - 2)),
                ('v2 rows missing', [version_2, *rows[:3], *rows[5:], '[Noise Data]', noise], names.format(len(F) - 2)),
                ('v2 no rows', [version_2], names.format(0)),
                ('v2 too many rows', [header.format(3), *rows], f'names 3 frequencies, but the file holds {len(F)}'),
                ('v2 no number', [header.format('many'), *rows], 'line 4: the number of frequencies')):
            with self.subTest(name), self.assertRaisesRegex(ValueError, message):
                read_s_parameters(self.write('bad.s2p', '\n'.join(lines)))

    def test_csv_columns(self):
        header = 'S11_dB,S11_deg,freq_MHz,S21 (dB),S21 (deg)'
        lines = []
        for i, f in enumerate(F):
            (a, b), (c, d) = ((20*math.log10(abs(z[i])), math.degrees(np.angle(z[i])))
                              for z in (self.values['s11'], self.values['s21']))
            lines.append(','.join(repr(float(x)) for x in (a, b, f*1e3, c, d)))
        data = self.check(self.write('s.csv', header + '\n' + '\n'.join(lines)), ('s11', 's21'))
        self.assertIsNone(data.s22)
        with self.assertRaisesRegex(ValueError, 's11_real'):
            read_s_parameters(self.write('bad.csv', 'frequency,s11_real,s11_imag,s21_real,s21_imag\n1,0,0,1,0\n'))

    def test_bad_files(self):
        for text, message in (('# GHz Z RI R 50\n1 1 0 1 0 1 0 1 0', 'not S-parameters'),
                              ('# GHz S RI R 50\n1 1 0 1 0', 'expected 9 numbers'),
                              ('# GHz S RI R 50\n' + '1 1 0 1 0 1 0 1 0\n'*2, 'positive and unique')):
            with self.assertRaisesRegex(ValueError, message):
                read_s_parameters(self.write('bad.s2p', text))
        with self.assertRaisesRegex(ValueError, 'two-port'):
            read_s_parameters(self.write('one.s1p', '1 0 0'))


class SignFlip(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.source = self.folder / 'positive.csv'
        self.source.write_text('frequency_ghz,eps_real,eps_imag,mu_real,mu_imag\n1,3,0.2,1.2,0\n2,2.9,0.3,1.1,0.05\n')

    def columns(self, flip):
        names = ('frequency', 'eps_real', 'eps_imag', 'mu_real', 'mu_imag')
        return [ColumnMapping(n, i, '', *(('GHz', 'Hz') if i == 0 else ('As written',)*2),
                              flip and n.endswith('imag')) for i, n in enumerate(names)]

    def test_positive_loss_becomes_loadable(self):
        target = self.folder / 'out.csv'
        with self.assertRaisesRegex(ValueError, 'Flip sign'):
            read_material_table(self.source)
        export_table(self.source, target, TableOptions(), self.columns(True))
        table = read_material_table(target)
        self.assertEqual(table.freq_ghz, [1.0, 2.0])
        self.assertEqual(table.eps_r, [3 - 0.2j, 2.9 - 0.3j])
        self.assertEqual(table.mu_r, [1.2 + 0j, 1.1 - 0.05j])
        self.assertNotIn('-0,', target.read_text() + ',')

    def test_flip_combines_with_units_and_needs_numbers(self):
        column = ColumnMapping('x', 0, '', 'GHz', 'MHz', True)
        rows = [row['x'] for _line, row in converted_rows(self.source, TableOptions(), [column])]
        self.assertEqual(rows, [-1000.0, -2000.0])
        self.source.write_text('name,x\nabc,1\n')
        with self.assertRaisesRegex(ValueError, 'invalid number'):
            list(converted_rows(self.source, TableOptions(header='Yes'), [ColumnMapping('n', 0, '', negate=True)]))

    def test_unflipped_text_is_unchanged(self):
        rows = list(converted_rows(self.source, TableOptions(), self.columns(False)))
        self.assertEqual(rows[0][1]['eps_imag'], '0.2')

    @unittest.skipIf(QApplication is None, 'PySide6 is not installed')
    def test_dialog_column(self):
        app = QApplication.instance() or QApplication([])
        dialog = FileConverterDialog(None, str(self.source))
        dialog.mapping.cellWidget(2, 5).setChecked(True)
        self.assertEqual([c.negate for c in dialog.snapshot()[2]], [False, False, True, False, False])
        # GRIM's RCS importer shares this dialog and keeps its five columns.
        importer = FileConverterDialog(None, str(self.source), importing=True)
        self.assertEqual(importer.mapping.columnCount(), 5)
        self.assertFalse(any(c.negate for c in importer.snapshot()[2]))
        for window in (dialog, importer):
            window.deleteLater()
        app.processEvents()


if __name__ == '__main__':
    unittest.main()
