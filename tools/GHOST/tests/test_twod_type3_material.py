"""2D material diagnostics must make a silent air substitution visible."""
from pathlib import Path
import unittest

from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.geometry.validation import GeometryAudit, type3_air_warnings
from ghost_backend.runs.quality import solver_report_text
from ghost_backend.twod.geometry import validate_geometry_snapshot_for_solver
from ghost_backend.twod.solver import solve_monostatic_rcs_2d


EXAMPLES = Path(__file__).resolve().parents[1] / 'ghost_backend/geometry/geometries/material_examples'


def square(flag):
    text = (EXAMPLES / 'type3_bulk_dielectric.geo').read_text()
    return parse_geometry(text.replace('3 0 0 1 0', f'3 0 0 1 {flag}') + '\n2 9 0 1 0\n')


class Type3MaterialTests(unittest.TestCase):
    def test_editor_and_solver_identify_ignored_flag(self):
        data = square('mat.2')
        report = validate_geometry_snapshot_for_solver(build_geometry_snapshot(*data), '.')
        warnings = type3_air_warnings(report)
        self.assertEqual(len(warnings), 1)
        self.assertIn('dielectric_square', warnings[0])
        self.assertIn('NEG_MAT=2', warnings[0])
        self.assertIn('TYPE 5', warnings[0])
        findings, _ = GeometryAudit(*data[1:], '.').run()
        self.assertIn(('WARN', 0, warnings[0]), findings)

    def test_correct_input_is_quiet_and_invalid_flags_still_fail(self):
        core = parse_geometry((EXAMPLES / 'type5_two_dielectrics.geo').read_text())
        for data in (square(0), core):
            report = validate_geometry_snapshot_for_solver(build_geometry_snapshot(*data), '.')
            self.assertFalse(type3_air_warnings(report))
        with self.assertRaises(ValueError):
            validate_geometry_snapshot_for_solver(build_geometry_snapshot(*square(-1)), '.')

    def test_air_side_is_unchanged_and_reported_once(self):
        def solve(flag):
            return solve_monostatic_rcs_2d(build_geometry_snapshot(*square(flag)),
                                           [1., 1.1], [12., 27.], geometry_units='meters')
        base, flagged = solve(0), solve(2)
        self.assertEqual(base['samples'], flagged['samples'])
        meta = flagged['metadata']
        warnings = type3_air_warnings(meta)
        self.assertEqual(len(warnings), 1)
        self.assertIn(warnings[0], solver_report_text(meta))
        self.assertTrue(meta['quality_gate']['passed'])

    def test_nested_air_void_and_two_material_core(self):
        text = (EXAMPLES / 'type5_two_dielectrics.geo').read_text()

        def solve(air, eps):
            data = parse_geometry(text.replace('2 4.4 -0.10', f'2 {eps} -0.10'))
            if air:
                inner = data[1][1]
                inner.seg_type = inner.properties[0] = '3'
                inner.x.reverse()
                inner.y.reverse()
            result = solve_monostatic_rcs_2d(build_geometry_snapshot(*data), [1.], [17.],
                                               geometry_units='meters')
            self.assertEqual(bool(type3_air_warnings(result['metadata'])), air)
            return [s['rcs_amp_real'] for s in result['samples']]

        self.assertEqual(solve(True, 9), solve(True, 25))
        self.assertNotEqual(solve(False, 9), solve(False, 25))
