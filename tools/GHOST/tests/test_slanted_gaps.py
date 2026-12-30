"""Slanted looks at a gap: GRIM's line expansion against an exact 3-D solution of a filled gap with ends.

    python -m unittest tests.test_slanted_gaps      # from the GHOST folder
"""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "studies/slanted_looks")]

import gaps
from ghost_backend.assembly.line_expansion import SeamCoefficients, expand_perimeter

RESIN = 3.4 - .034j


class SlantedGaps(unittest.TestCase):
    def test_a_filled_gap_with_ends(self):
        width, depth, tilts, cuts = .001, .002, np.radians([0., 30., 45., 60.]), np.radians([40., 90., 120.])
        lengths = np.arange(.06, .121, .015)
        exact, solved = np.zeros((len(lengths), 4, 3, 2)), gaps.Shared(width, 10., lengths, 4, 2.)
        for i, length in enumerate(lengths):
            solved.solve(solved.outer(length), depth, RESIN, 1.)
            for j, tilt in enumerate(tilts):
                for k, cut in enumerate(cuts):
                    field = solved.field(tilt, cut)
                    exact[i, j, k] = abs(field[0, 0]), abs(field[1, 1])
        # The 2-D response over cut angle and frequency, as GHOST would give it: field = B * length / (4 pi).
        angles, stored = np.arange(0., 181., 5.), np.arange(5., 10.1, .5)
        table = 4 * np.pi * np.array([[np.diag(v) for v in gaps.Slot(width, depth, RESIN, f, modes=6).line(0., np.radians(angles))]
                                      for f in stored])
        looks = np.array([gaps.Slot.look(None, tilt, cut)[0] for tilt in tilts for cut in cuts])
        errors = {}
        for corrected in (False, True):
            seam = SeamCoefficients(10., angles, table[-1, :, 0], table[-1, :, 1], **(
                dict(slant_frequencies_ghz=stored, slant_te=table[:, :, 1]) if corrected else {}))
            level = []
            for length in lengths:
                # The gap lies along z in a skin that faces +y, so VV is the field along it and HH the one across it.
                line = np.array([[[0., 0., -length/2], [0., 0., length/2]]])
                out = expand_perimeter(line, seam, None, looks, segment_normals=np.broadcast_to([0., 1., 0.], (1, 2, 3)))
                level.append(np.stack((abs(out["F_vv"]), abs(out["F_hh"])), axis=-1).reshape(4, 3, 2))
            power = lambda values: (np.array(values)**2).mean(axis=0)
            errors[corrected] = 10*np.log10(power(level)/power(exact))
        along, across = 0, 1
        self.assertLess(abs(errors[True][0]).max(), .8)                             # square to the line
        np.testing.assert_array_equal(errors[True][..., along], errors[False][..., along])
        self.assertLess(abs(errors[True][:3, :, along]).max(), 3.)
        self.assertLess(abs(errors[True][:3, :, across]).max(), 2.5)
        self.assertLess(abs(errors[True][3, :, across]).max(), 4.)
        self.assertGreater(errors[False][2, :, across].min(), 5.)                   # 45 degrees, not corrected
        self.assertGreater(errors[False][3, :, across].min(), 10.)


if __name__ == "__main__":
    unittest.main()
