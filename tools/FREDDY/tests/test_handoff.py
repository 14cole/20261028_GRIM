"""Impedance exports must survive the linear interpolation used by GHOST."""
from dataclasses import replace
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

from ibc.batch import export_pec_ibc_thickness_batch, plan_ibc_thickness_batch
from ibc.compute import (C0, ETA0, INCH_TO_M, ConstantMaterial, LoadedLayer,
                         compute_stack_impedance_many, make_frequency_sweep)
from ibc.ghost_coating import assess_scalar_coating, coating_report_text
from ibc.impedance_rows import MIN_RELATIVE_INTERVAL, ROW_TOLERANCE, refine_impedance_rows

GHOST = Path(__file__).resolve().parents[2] / 'GHOST'
SWEEP = make_frequency_sweep(2, 18, 0.5)
FINE = np.linspace(2, 18, 16001)


def slab(eps, mu=1, inches=0.25):
    return LoadedLayer(inches * INCH_TO_M, False, 0.0, ConstantMaterial(complex(eps), complex(mu)), None)


def reflection(z):
    z = np.asarray(z)
    return (z - ETA0) / (z + ETA0)


def solver(layers):
    return lambda frequencies: compute_stack_impedance_many(list(frequencies), layers, 'pec')


def interpolated_error(rows_f, rows_z, layers):
    rows_z = np.asarray(rows_z)
    line = np.interp(FINE, rows_f, rows_z.real) + 1j * np.interp(FINE, rows_f, rows_z.imag)
    return np.abs(reflection(line) - reflection(solver(layers)(FINE)))


class RefinedRows(unittest.TestCase):
    def test_resonant_coatings_keep_their_reflection_between_rows(self):
        stacks = {'low loss': [slab(3 - 0.01j)], 'several resonances': [slab(4 - 0.01j, inches=2)],
                  'two layers': [slab(2.2 - 0.002j, inches=0.2), slab(10 - 0.05j, inches=0.1)],
                  'lossless': [slab(3)]}
        for name, layers in stacks.items():
            with self.subTest(name):
                solve = solver(layers)
                self.assertGreater(interpolated_error(SWEEP, solve(SWEEP), layers).max(), 0.5)
                rows = refine_impedance_rows(SWEEP, solve)
                self.assertLess(interpolated_error(rows.frequencies, rows.impedance, layers).max(),
                                1.1 * ROW_TOLERANCE)
                self.assertGreater(rows.before, 0.5)
                self.assertLessEqual(rows.after, ROW_TOLERANCE)

    def test_requested_rows_are_kept_exactly(self):
        solve = solver([slab(3 - 0.01j)])
        rows = refine_impedance_rows(SWEEP, solve)
        self.assertEqual([rows.frequencies[i] for i in rows.requested], SWEEP)
        self.assertEqual([rows.impedance[i] for i in rows.requested], solve(SWEEP))
        self.assertEqual(rows.impedance, solve(rows.frequencies))
        self.assertGreater(rows.added, 0)

    def test_smooth_absorber_and_single_frequency_add_nothing(self):
        layers = [slab(6 - 1j, 1.5 - 0.5j, 0.06)]
        self.assertEqual(refine_impedance_rows(SWEEP, solver(layers)).frequencies, SWEEP)
        self.assertEqual(refine_impedance_rows([5.0], solver(layers)).frequencies, [5.0])

    def test_long_sweeps_are_solved_in_parts(self):
        frequencies = make_frequency_sweep(2, 18, 0.0002)
        sizes, solve = [], solver([slab(8 - 2j, 1.5 - 0.5j, 0.09)])

        def counted(f):
            sizes.append(len(f))
            return solve(f)
        rows = refine_impedance_rows(frequencies, counted)  # one call was above the solver's memory limit
        self.assertEqual(rows.frequencies, frequencies)
        self.assertLessEqual(max(sizes), len(frequencies))

    def test_row_limit_splits_the_worst_intervals_and_reports_the_rest(self):
        layers = [slab(4 - 0.01j, inches=2)]
        rows = refine_impedance_rows(SWEEP, solver(layers), max_added=5)
        self.assertEqual(rows.added, 5)
        self.assertGreater(rows.unresolved, 0)
        self.assertGreater(rows.after, ROW_TOLERANCE)
        self.assertIn('row limit', rows.note())

    def test_step_change_stops_at_the_minimum_interval(self):
        def solve(frequencies):
            return [complex(100 if f < 5.3 else 1000) for f in frequencies]
        rows = refine_impedance_rows([5.0, 6.0], solve)
        self.assertEqual(rows.unresolved, 1)
        self.assertLess(rows.added, 30)
        self.assertGreater(min(np.diff(rows.frequencies)), 0.4 * MIN_RELATIVE_INTERVAL * 5)

    def test_open_circuit_sample_is_handled(self):
        # The impedance is infinite at 5 GHz, which is a tested midpoint here.
        def solve(frequencies):
            return [complex(np.inf) if f == 5 else 1j / (f - 5) * 1e3 for f in frequencies]
        rows = refine_impedance_rows([4.0, 6.0], solve)
        self.assertTrue(np.isfinite(rows.impedance).all())

    def test_exact_quarter_wave_row(self):
        layers = [slab(4, inches=C0 / (4 * 2 * 5e9) / INCH_TO_M)]
        rows = refine_impedance_rows([4.0, 5.0, 6.0], solver(layers))
        self.assertLessEqual(rows.after, ROW_TOLERANCE)


class Exports(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.layers = [slab(3 - 0.02j)]

    def export(self, **options):
        items = plan_ibc_thickness_batch(self.folder, 'ibc', '0.05', '0.35', '0.1', 'in')
        results = {}
        export_pec_ibc_thickness_batch(items, self.layers, 0, SWEEP,
                                       on_result=lambda item, rows: results.update({item.path: rows}), **options)
        return items, results

    def test_batch_files_read_by_ghost_keep_the_reflection(self):
        if not (GHOST / 'ghost_backend').is_dir():
            self.skipTest('GHOST is not next to FREDDY')
        sys.path.insert(0, str(GHOST))
        self.addCleanup(sys.path.remove, str(GHOST))
        from ghost_backend.twod.geometry import _load_impedance_csv
        worst = {}
        for refine in (False, True):
            items, _results = self.export(refine_rows=refine)
            errors = []
            for item in items:
                table = _load_impedance_csv(str(item.path))
                stack = [replace(self.layers[0], thickness_m=item.thickness_in * INCH_TO_M)]
                sampled = [table.sample(f) for f in FINE[::8]]
                exact = solver(stack)(FINE[::8])
                errors.append(np.abs(reflection(sampled) - reflection(exact)).max())
            worst[refine] = max(errors)
        self.assertGreater(worst[False], 0.5)
        self.assertLess(worst[True], 1.1 * ROW_TOLERANCE)

    def test_added_rows_stay_inside_the_batch_limit(self):
        limit = 4 * len(SWEEP) + 10
        _items, results = self.export(max_total_points=limit)
        self.assertLessEqual(sum(len(r.frequencies) for r in results.values()), limit)
        self.assertGreater(sum(r.added for r in results.values()), 0)

    def test_coating_check_reports_the_exported_rows(self):
        report = assess_scalar_coating(SWEEP, self.layers, angles=(0.0,))
        self.assertGreater(report['requested_rows_reflection_error_max'], 0.5)
        self.assertLessEqual(report['export_rows_reflection_error_max'], ROW_TOLERANCE)
        self.assertGreater(report['export_added_rows'], 0)
        self.assertIn('row(s) that the export adds', coating_report_text(report))
        off = assess_scalar_coating(SWEEP, self.layers, angles=(0.0,), refine_rows=False)
        self.assertIn('adding rows is switched off', coating_report_text(off))
        self.assertNotIn('that the export adds', coating_report_text(off))


if __name__ == '__main__':
    unittest.main()
