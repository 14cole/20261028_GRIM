"""Impedance export with tolerances, its summary, and the Results panel that shows it."""
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from ibc.analysis_data import impedance_result
from ibc.compute import (INCH_TO_M, ConstantMaterial, LoadedLayer, UncertaintyConfig, compute_angle_metrics_many,
                         compute_stack_impedance_many, make_frequency_sweep)
from ibc.uncertainty import impedance_envelope

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPaintDevice
    from PySide6.QtWidgets import QApplication, QWidget
    from ibc.sweep_results import SweepResultsPanel
    from ibc.ui import ImpedanceGui
except ImportError:
    ImpedanceGui = None

SWEEP = make_frequency_sweep(2, 18, 0.5)
OFF, ON = UncertaintyConfig(False, 0, 0, 0), UncertaintyConfig(True, 2, 3, 0)


def stack(*layers):
    return [LoadedLayer(inches*INCH_TO_M, False, 0.0, ConstantMaterial(complex(eps), complex(mu)), None)
            for eps, mu, inches in layers]


LOSSLESS = stack((3.5, 1, 0.09), (2.1, 1, 0.125))
ABSORBER = stack((3 - 0.15j, 1.2 - 0.1j, 0.25), (9 - 2j, 1.6 - 0.8j, 0.03))


@unittest.skipIf(ImpedanceGui is None, 'PySide6 is not installed')
class ImpedanceExport(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/'coating.csv'
        self.report = self.path.with_name('coating_uncertainty.csv')
        self.gui = SimpleNamespace(_stats=lambda values: ImpedanceGui._stats(None, values),
                                   _widest_band=ImpedanceGui._widest_band)
        self.gui._summarize_frequency_run = lambda *args: ImpedanceGui._summarize_frequency_run(self.gui, *args)

    def export(self, layers, uncertainty, refine_rows=True, sweep=SWEEP):
        capture = ImpedanceGui._compute_frequency_mode(
            self.gui, layers, 'pec', uncertainty, sweep, 'te', refine_rows)
        metrics = compute_angle_metrics_many(capture['frequencies'], 0.0, layers, 'te')
        result = impedance_result(capture['frequencies'], capture, metrics, 'pec', 'context')
        result.notice, result.summary = capture['notice'], capture['summary']
        files = capture['export']
        count = files.write(files.paths(self.path))
        self.assertEqual(count, len(capture['frequencies']))
        return count, result.summary, result

    @staticmethod
    def rows(path):
        lines = [line for line in path.read_text(encoding='utf-8-sig').splitlines() if not line.startswith('#')]
        return np.array([[float(x) for x in line.split(',')] for line in lines[1:]])

    def test_lossless_layers_with_tolerances_are_exported(self):
        count, text, result = self.export(LOSSLESS, ON)
        self.assertGreater(count, len(SWEEP))
        nominal, bounds = self.rows(self.path), self.rows(self.report)
        self.assertEqual(len(nominal), count)
        np.testing.assert_allclose(bounds[:, 0], np.array(SWEEP)*1e9)
        envelope = impedance_envelope(SWEEP, LOSSLESS, 'pec', ON)
        np.testing.assert_allclose(bounds[:, 3], envelope['impedance_bounds']['real_min'], atol=1e-9)
        np.testing.assert_allclose(bounds[:, 6], envelope['impedance_bounds']['imag_max'], rtol=1e-9)
        self.assertIn('Tolerance bounds cover the 33 requested frequencies', text)
        self.assertEqual(result.notice, '')  # nothing went wrong

    def test_infinite_impedance_in_the_tolerance_range_keeps_the_nominal_file(self):
        self.report.write_text('older report')
        with patch('ibc.uncertainty.impedance_envelope', side_effect=ValueError('Nonfinite impedance.')):
            count, text, result = self.export(LOSSLESS, ON)
        self.assertEqual(len(self.rows(self.path)), count)
        self.assertEqual(self.report.read_text(), 'older report')
        for words in (text, result.notice):
            self.assertIn('No tolerance bounds or uncertainty report: Nonfinite impedance.', words)
        self.assertEqual((result.lower, result.upper, result.impedance_bounds), ({}, {}, {}))

    def test_requested_rows_keep_their_values(self):
        self.export(LOSSLESS, OFF)
        table = self.rows(self.path)
        kept = table[np.isin(table[:, 0], np.array(SWEEP)*1e9)]
        exact = np.array(compute_stack_impedance_many(SWEEP, LOSSLESS, 'pec'))
        np.testing.assert_array_equal(kept[:, 1] + 1j*kept[:, 2], exact)

    def test_long_sweeps_fit_the_study_limit(self):
        sweep = make_frequency_sweep(2, 18, 16/240_000)
        with patch.object(ImpedanceGui, '_summarize_frequency_run'):
            result = ImpedanceGui._compute_frequency_mode(
                self.gui, stack((3 - 0.01j, 1, 0.25)), 'pec', OFF, sweep, 'te', True)
        self.assertGreaterEqual(len(result['frequencies']), len(sweep))

    def test_summary_and_results_panel_agree(self):
        class Host(QWidget):
            _colors = dict.fromkeys(('plot_text', 'text', 'plot_spine', 'plot_grid', 'muted_text'), '#101010')
            _colors.update(dict.fromkeys(('plot_bg', 'plot_axes_bg'), '#ffffff'))
            _show_guide = _save_plot = job_is_running = lambda *_args: False

        app = QApplication.instance() or QApplication([])
        host = Host()
        panel = SweepResultsPanel(host, 'Impedance')
        for uncertainty in (OFF, ON):
            for refine in (True, False):
                with self.subTest(uncertainty=uncertainty.enabled, refine=refine):
                    count, text, result = self.export(ABSORBER, uncertainty, refine)
                    self.assertEqual(count > len(SWEEP), refine)
                    panel.set_result(result)
                    nominal, worst = (group[0] for group in panel.performance()[:2])
                    self.assertGreater(nominal.widest_ghz, 0.1)
                    self.assertIn(f'at 0 deg: {nominal.widest_ghz:.3f} GHz', text)
                    self.assertIn(f'/ {nominal.worst_db:.3f}\n', text)
                    self.assertTrue(panel.notice.isHidden())
                    self.assertEqual(panel.has_bounds('metal_loss_db'), uncertainty.enabled)
                    self.assertEqual('Tolerance bounds cover' in text, refine and uncertainty.enabled)
                    for view in ('Resistance', 'Reactance', 'Frequency curves', 'Power balance'):
                        panel.view.setCurrentText(view)
                        self.assertEqual(len(panel.figure.axes[0].lines[0].get_xdata()), count, view)
                    if not uncertainty.enabled:
                        continue
                    self.assertGreaterEqual(worst.worst_db, nominal.worst_db - 1e-9)
                    panel.view.setCurrentText('Tolerance envelope')
                    self.assertEqual(len(panel.figure.axes[0].lines[0].get_xdata()), len(SWEEP))
                    panel.view.setCurrentText('Frequency curves')
                    for bound in (1, 2, 3):
                        panel.bound.setCurrentIndex(bound)
                        self.assertEqual(len(panel.figure.axes[0].lines[0].get_xdata()), len(SWEEP))
                    panel.bound.setCurrentIndex(0)
        app.processEvents()
        panel.close()

    def test_the_table_beside_the_tolerance_envelope_shows_the_worst_case(self):
        """Whatever was chosen in another view before: the bound can't be chosen in this one."""
        app = QApplication.instance() or QApplication([])
        gui = ImpedanceGui()
        panel = gui.analysis_panels['Impedance']
        result = self.export(ABSORBER, ON)[2]
        panel.set_result(result)
        nominal, worst, best = (group[0] for group in panel.performance())
        self.assertEqual(len({nominal.worst_db, worst.worst_db, best.worst_db}), 3)
        saved = []

        def table():
            return panel.table.horizontalHeaderItem(4).text(), panel.table.item(0, 4).data(Qt.UserRole + 1)

        def save(path, *args, **options):
            saved.append((options['bound'], args[2][0].worst_db))
            return 1

        envelope = ('Worst analyzed (dB)', worst.worst_db)
        for index, expected in enumerate((('Worst nominal (dB)', nominal.worst_db), envelope,
                                          ('Worst lower (dB)', best.worst_db),
                                          ('Worst nominal (dB)', nominal.worst_db))):  # the span has no reflection
            with self.subTest(panel.bound.itemText(index)):
                panel.view.setCurrentText('Frequency curves')
                panel.bound.setCurrentIndex(index)
                self.assertEqual(table(), expected)
                self.assertFalse(panel.bound.isHidden())
                panel.view.setCurrentText('Tolerance envelope')
                self.assertEqual(table(), envelope)
                self.assertTrue(panel.bound.isHidden())
                with (patch('ibc.sweep_results.write_comparison_report', save),
                      patch('ibc.sweep_results.QFileDialog.getSaveFileName', return_value=(str(self.path.with_name('table.csv')), '')),
                      patch.object(gui, '_run_background_task', lambda _title, worker, *_: worker())):
                    panel.export_comparison()
                self.assertEqual(saved.pop(), ('upper analyzed', worst.worst_db))
        panel.view.setCurrentText('Frequency curves')
        self.assertFalse(panel.bound.isHidden())
        panel.set_result(self.export(ABSORBER, OFF)[2])
        self.assertEqual(table(), ('Worst (dB)', nominal.worst_db))
        gui.deleteLater()
        app.processEvents()

    def test_every_widget_answers_when_the_monitor_scaling_changes(self):
        """Qt then calls QWidget.metric(), so an attribute of that name ends GRIM."""
        app = QApplication.instance() or QApplication([])
        gui = ImpedanceGui()
        for widget in (gui, *gui.findChildren(QWidget)):
            with self.subTest(type(widget).__name__):
                self.assertGreater(widget.metric(QPaintDevice.PaintDeviceMetric.PdmDpiY), 0)
        gui.deleteLater()
        app.processEvents()

    def test_older_projects_get_the_default_for_added_rows(self):
        app = QApplication.instance() or QApplication([])
        gui = ImpedanceGui()
        state = gui._collect_project_state()
        self.assertIs(state['controls'].pop('ibc_refine_rows'), True)
        gui.ibc_refine_rows_var.set(False)
        gui._apply_project_state(state)
        self.assertTrue(gui.ibc_refine_rows_var.get())
        gui._apply_project_state(dict(state, controls=dict(state['controls'], ibc_refine_rows=False)))
        self.assertFalse(gui.ibc_refine_rows_var.get())
        gui.deleteLater()
        app.processEvents()


if __name__ == '__main__':
    unittest.main()
