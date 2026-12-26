"""The corner grading study: its rules, its exact strip solution and the automatic mode."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'studies'/'corner_grading'))
import certified
import corners
import strip
from ghost_backend.twod import geometry


class CornerStudyTests(unittest.TestCase):
    def test_rules_keep_the_count_and_respect_the_smallest_panel(self):
        production = geometry._sharp_grading_levels
        halvings = production(.5, .015, .015, .3)
        with corners.installed('now', 1):
            self.assertIs(geometry._sharp_grading_levels, production)
        for rule, ratio in (('today', .5), ('same:0.25', .25)):
            with corners.installed(rule, 1):
                self.assertEqual(geometry._sharp_grading_levels(.5, .015, .015, .3), halvings)
                self.assertEqual(geometry.JUNCTION_GRADING_RATIO, ratio)
                deep = geometry._sharp_grading_levels(.05, .015, .015, .3)
                self.assertGreater(.015*ratio**(deep-1), geometry.SHARP_GRADING_MIN_PANEL_M)
                with self.assertRaises(NotImplementedError):
                    geometry._sharp_grading_levels(.1, .015, .015, .3, sensitive=True)
        self.assertEqual(geometry.JUNCTION_GRADING_RATIO, .2)
        self.assertGreater(corners.order_levels(3, .5, .075, .075, .3), corners.order_levels(1, .5, .015, .015, .3))

    def test_exact_strip_and_the_gain_at_equal_unknowns(self):
        exact = np.sqrt(8*np.pi*1e9/strip.C0*strip.strip_width(1., corners.ANGLES))
        errors, counts = [], []
        for rule in ('today', 'now', 'deep:0.2'):
            fields, report = corners.solve('strip', 1., 3, 6 if rule.startswith('deep') else 4, rule)
            errors.append((abs(abs(fields)-exact)/exact.max(0)).max()); counts.append(report['n'])
        self.assertLess(errors[2], 1e-5)          # 5e-6 of it is the sheet's 0.001 ohm
        self.assertEqual(counts[0], counts[1])
        self.assertLess(errors[1], errors[0]/8)

    def test_automatic_mode_on_sharp_inner_and_thin_corners(self):
        # Before the elements were graded like the linear panels, the errors were 3.0e-4 (knife) and
        # 3.2e-4 (cavity). The ends of the dielectric plate still need the older stretching: graded
        # only, its error was 1.7e-4. The inner corners of the cavity must not have it: 6.9e-5.
        for shape, frequency, limit, unknowns in (('knife', 4., 4e-5, 336), ('duct', 2., 2e-5, 600), ('thin glass', 4., 3e-5, 612)):
            with self.subTest(shape=shape):
                reference = corners.solve(shape, frequency, 3, 8, 'deep:0.2')[0]
                fields, report = certified.certified(shape, frequency, 'automatic', 'now')
                self.assertTrue(report['certified'] and report['higher_order'])
                self.assertLess(max(corners.score(fields, reference)['err']), limit)
                self.assertLessEqual(report['n'], unknowns)


if __name__ == '__main__':
    unittest.main()
