"""Impedance and Off Angle plot first and write their CSV files only on request."""
import csv
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PySide6.QtWidgets import QApplication
    from ibc import ui
    from ibc.compute import LayerConfig
    from ibc.ui_controls import CollapsibleFrame
except ImportError:
    ui = None


@unittest.skipIf(ui is None, 'PySide6 is not installed')
class RunExports(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.folder)  # nothing may be written here either
        self.app = QApplication.instance() or QApplication([])
        self.gui = ui.ImpedanceGui()
        self.addCleanup(self.gui.deleteLater)
        self.gui.layers = [LayerConfig(0.1, False, '', '', 0.0, material_source='constant',
                                       constant_eps_real=4.0, constant_eps_imag=-0.4)]
        for var, value in ((self.gui.f_step_var, '1'), (self.gui.angle_f_step_var, '1'),
                           (self.gui.angle_step_var, '40')):
            var.set(value)
        self.events = []
        self.gui.nominal_artifact_exported.connect(lambda kind, path: self.events.append((kind, Path(path).name)))
        self.gui.nominal_artifact_cleared.connect(lambda: self.events.append('cleared'))

    def finish(self):
        end = time.monotonic() + 30
        while self.gui.job_is_running() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.005)
        self.app.processEvents()
        self.assertFalse(self.gui.job_is_running())

    def export(self, mode, name, replace=True):
        path = str(self.folder / name) if name else ''
        with patch.object(ui.filedialog, 'asksaveasfilename', return_value=path), \
                patch.object(ui.messagebox, 'askyesno', return_value=replace) as question, \
                patch.object(ui.messagebox, 'showwarning') as warning:
            self.gui._export_run_csv(mode)
            self.finish()
        return question.call_count, warning.call_count

    def files(self):
        return sorted(path.name for path in self.folder.iterdir())

    def test_impedance(self):
        self.gui.uncertainty_var.set(True)
        self.gui._compute_impedance()
        self.finish()
        panel = self.gui.analysis_panels['Impedance']
        self.assertIsNotNone(panel.result)
        self.assertEqual((self.files(), self.events), ([], []))
        self.export('Impedance', '')  # canceled
        self.assertEqual(self.files(), [])
        self.assertEqual(self.export('Impedance', 'coating.csv'), (0, 0))
        self.assertEqual(self.files(), ['coating.csv', 'coating_uncertainty.csv'])
        self.assertEqual(self.events, [('ibc', 'coating.csv')])
        written = (self.folder / 'coating.csv').read_bytes()
        self.assertEqual(written.splitlines()[0], b'frequency_hz,resistance_ohm,reactance_ohm')
        # The save window asks about the chosen file; FREDDY about the report beside it.
        self.assertEqual(self.export('Impedance', 'coating.csv', replace=False), (1, 0))
        # A new run makes the CSV of the earlier one unfit for GHOST.
        self.gui.uncertainty_var.set(False)
        self.gui._compute_impedance()
        self.finish()
        self.assertEqual(self.events, [('ibc', 'coating.csv'), 'cleared'])
        self.export('Impedance', 'coating.csv')
        self.assertIn('coating_uncertainty.csv is from an earlier export', self.gui.status_var.get())
        self.assertEqual((self.folder / 'coating.csv').read_bytes(), written)

    def test_air_backing_is_not_offered_to_ghost(self):
        self.gui.backing_var.set('air')
        self.gui._compute_impedance()
        self.finish()
        self.assertEqual(self.export('Impedance', 'air.csv'), (0, 1))
        self.assertEqual(self.events, [])
        self.assertIn(b'free_space_backed', (self.folder / 'air.csv').read_bytes())

    def test_off_angle_writes_one_file_per_polarization(self):
        self.gui._compute_off_angle()
        self.finish()
        self.assertEqual(self.files(), [])
        self.assertEqual(self.export('Off Angle', 'angle.csv'), (0, 0))
        self.assertEqual(self.files(), ['angle_TE.csv', 'angle_TM.csv'])
        self.assertEqual(self.export('Off Angle', 'angle.csv', replace=False), (1, 0))
        lines = (self.folder / 'angle_TE.csv').read_text().splitlines()
        self.assertEqual(len(lines), 1 + 18*3)
        self.assertEqual(lines[0], 'frequency_hz,angle_deg,pec_reflection_db,pec_reflection_phase_deg,'
                         'pec_absorbed_power_db,air_reflection_db,air_reflection_phase_deg,air_absorbed_power_db,'
                         'transmission_db,transmission_phase_deg')
        self.assertEqual(self.events, [])

    def test_excel_can_read_every_table(self):
        """Without the UTF-8 mark, Excel takes a file for the letters of Windows, and each comma starts a column."""
        self.gui.uncertainty_var.set(True)
        self.gui.f_start_var.set('2')
        self.gui.f_step_var.set('0.01')  # 1,601 rows: the note must not split at that comma
        self.gui.layers[0].constant_eps_imag = -0.0004  # sharp enough for added rows
        self.gui.layers[0].inv_t_min_in, self.gui.layers[0].inv_t_max_in, self.gui.layers[0].inv_t_accuracy_in = 0.09, 0.11, 0.01
        self.gui._refresh_layers()
        for compute, mode in ((self.gui._compute_impedance, 'Impedance'), (self.gui._compute_off_angle, 'Off Angle')):
            compute()
            self.finish()
            self.export(mode, f'{mode}.csv')
            with patch('ibc.sweep_results.QFileDialog.getSaveFileName', return_value=(str(self.folder / f'{mode} comparison.csv'), '')):
                self.gui.analysis_panels[mode].export_comparison()
                self.finish()
        self.gui.thickness_tab.run()
        self.finish()
        with patch.object(ui.filedialog, 'asksaveasfilename', return_value=str(self.folder / 'Thickness.csv')):
            self.gui.thickness_tab.export_csv()
            self.finish()
        for_solvers = {'Impedance.csv', 'Off Angle_TE.csv', 'Off Angle_TM.csv'}  # plain letters, no mark
        reports = {name for name in self.files() if name not in for_solvers}
        self.assertEqual(len(self.files()), len(for_solvers) + len(reports))
        self.assertLessEqual({'Impedance_uncertainty.csv', 'Impedance comparison.csv', 'Off Angle comparison_TE.csv'}, reports)
        self.assertTrue(any(name.startswith('Thickness') for name in reports))
        for name in self.files():
            data = (self.folder / name).read_bytes()
            with self.subTest(name):
                self.assertEqual(data.startswith(b'\xef\xbb\xbf'), name in reports)
                self.assertEqual(data.isascii(), name in for_solvers)
        with (self.folder / 'Impedance_uncertainty.csv').open(encoding='utf-8-sig', newline='') as stream:
            rows = list(csv.reader(stream))
        self.assertEqual([len(row) for row in rows if row[0].startswith('#')], [1, 1])
        for row in rows[3:]:
            self.assertLessEqual(max(len(value.strip('-').split('e')[0].replace('.', '').strip('0')) for value in row), 12)
        self.assertIn('(thickness ±5%; ε ±5%; μ ±5%)', rows[0][0])
        self.assertIn('cover the 1601 requested frequencies; not', rows[1][0])

    def test_an_export_does_not_change_the_project(self):
        project = self.folder / 'coating.json'
        with patch.object(ui.filedialog, 'asksaveasfilename', return_value=str(project)):
            self.assertTrue(self.gui._save_project())
        proposed = []

        def save_as(**options):
            proposed.append(options['initialfile'])
            return options['initialfile']
        for compute, mode in ((self.gui._compute_impedance, 'Impedance'), (self.gui._compute_off_angle, 'Off Angle')):
            compute()
            self.finish()
            for asksaveasfilename in (save_as, lambda **_: str(self.folder / f'other {mode}.csv')):
                with patch.object(ui.filedialog, 'asksaveasfilename', asksaveasfilename):
                    self.gui._export_run_csv(mode)
                    self.finish()
                self.assertFalse(self.gui.is_dirty())
        self.assertEqual(proposed, [str(self.folder / name) for name in ('impedance_out.csv', 'angle_out.csv')])
        self.assertEqual(len(self.files()), 1 + 2*(1 + 2))
        # The names are still saved, relative to the project.
        self.assertTrue(self.gui._save_project())
        self.assertIn('"output": "other Impedance.csv"', project.read_text(encoding='utf-8'))
        self.gui.f_step_var.set('2')
        self.assertTrue(self.gui.is_dirty())

    def test_advanced_is_closed_until_a_project_uses_it(self):
        def opened():
            pages = [self.gui.mode_stack.widget(self.gui._mode_labels.index(name))
                     for name in ('Impedance', 'IBC Batch', 'Off Angle', 'Material Mix')]
            return [frame._expanded for page in pages for frame in page.findChildren(CollapsibleFrame)
                    if frame._text == 'Advanced']
        self.assertEqual(opened(), [False]*4)
        state = self.gui._collect_project_state()
        state['controls'].update(ibc_refine_rows=False, angle_uncertainty=True, mix_uncertainty=True)
        self.gui._apply_project_state(state)
        self.assertEqual(opened(), [True]*4)

    def test_inverse_design_shows_the_tolerances_that_it_scores_with(self):
        self.assertFalse(self.gui.inv_advanced._expanded)
        self.gui.inv_unc_eps_pct_var.set('2.5')
        self.assertTrue(self.gui.inv_unc_check.isChecked())
        self.assertEqual(self.gui.inv_unc_check.text(),
                         'Shared stack variation: thickness ±5.0%, εr ±2.5%, μr ±5.0%')
        self.gui.inv_unc_check.click()
        self.assertEqual(self.gui.inv_unc_check.text(), 'Shared stack variation')


if __name__ == '__main__':
    unittest.main()
