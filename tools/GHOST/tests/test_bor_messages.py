"""What the solver of round bodies says about bodies it doesn't support."""
import unittest

from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry

GLASS = 'IBCS_Resistances:\n\nDielectrics:\n1 3 -0.2 1 0\n2 2 0 1 0\n'
UPPER = 'Segment: upper 3\nproperties: 3 -10 0 1 0\n0 .06 .03 .06\n.03 .06 .03 0\n'
LOWER = 'Segment: lower 3\nproperties: 3 -10 0 2 0\n.03 0 .03 -.06\n.03 -.06 0 -.06\n'
BETWEEN = 'Segment: between 5\nproperties: 5 -10 0 2 1\n0 0 .03 0\n'
CORE = 'Segment: core 4\nproperties: 4 -10 0 1 0\n0 .06 .03 .06\n.03 .06 .03 -.06\n.03 -.06 0 -.06\n'


class Unsupported(unittest.TestCase):
    def message(self, *segments):
        body = build_geometry_snapshot(*parse_geometry('Title: body\n'+''.join(segments)+GLASS))
        with self.assertRaises(ValueError) as raised:
            solve_monostatic_rcs_bor(body, [3.], [0.], geometry_units='meters')
        return str(raised.exception)

    def test_two_dielectrics_without_a_conductor(self):
        text = self.message(UPPER, LOWER, BETWEEN)
        self.assertIn('several dielectrics without a conductor', text)
        self.assertNotIn('TYPE 2', text)

    def test_a_core_without_the_surface_of_its_coating(self):
        text = self.message(CORE)
        self.assertIn('outer surface of the coating', text)
        self.assertNotIn('TYPE 2', text)


if __name__ == '__main__':
    unittest.main()
