"""The corner grading study: its rules, its exact strip solution and its changed automatic mesh."""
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
        today = geometry._sharp_grading_levels(.5, .015, .015, .3)
        with corners.installed('same:0.2', 1):
            self.assertEqual(geometry._sharp_grading_levels(.5, .015, .015, .3), today)
            self.assertEqual(geometry.JUNCTION_GRADING_RATIO, .2)
            deep = geometry._sharp_grading_levels(.05, .015, .015, .3)
            self.assertGreater(.015*.2**(deep-1), geometry.SHARP_GRADING_MIN_PANEL_M)
            with self.assertRaises(NotImplementedError):
                geometry._sharp_grading_levels(.1, .015, .015, .3, sensitive=True)
        self.assertEqual(geometry.JUNCTION_GRADING_RATIO, .5)
        self.assertGreater(corners.order_levels(3, .5, .075, .075, .3), corners.order_levels(1, .5, .015, .015, .3))

    def test_exact_strip_and_the_gain_at_equal_unknowns(self):
        exact = np.sqrt(8*np.pi*1e9/strip.C0*strip.strip_width(1., corners.ANGLES))
        errors, counts = [], []
        for rule in ('today', 'same:0.2', 'deep:0.2'):
            fields, report = corners.solve('strip', 1., 3, 6 if rule.startswith('deep') else 4, rule)
            errors.append((abs(abs(fields)-exact)/exact.max(0)).max()); counts.append(report['n'])
        self.assertLess(errors[2], 1e-5)          # 5e-6 of it is the sheet's 0.001 ohm
        self.assertEqual(counts[0], counts[1])
        self.assertLess(errors[1], errors[0]/8)

    def test_automatic_mode_with_the_exponent_rule(self):
        reference = corners.solve('knife', 4., 3, 8, 'deep:0.2')[0]
        production = geometry._build_panels
        fields, reports = zip(*(certified.certified('knife', 4., *job) for job in (('automatic', 'today'), ('exponent', 'same:0.2'))))
        self.assertIs(geometry._build_panels, production)
        before, after = (max(corners.score(f, reference)['err']) for f in fields)
        self.assertTrue(all(r['certified'] and r['higher_order'] for r in reports))
        self.assertLess(reports[1]['n'], reports[0]['n'])
        self.assertLess(after, before/5)


if __name__ == '__main__':
    unittest.main()
