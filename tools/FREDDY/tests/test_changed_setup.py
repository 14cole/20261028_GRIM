"""A result says when the setup has changed since its run, and what each result is of."""
import csv
import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox, QTabWidget, QWidget
    from ibc import analysis_workflow, thickness_ui, ui
    from ibc.compute import LayerConfig
    from ibc.robust_ui import VerificationDialog
except ImportError:
    ui = None

CHANGED = 'Setup changed since this run.'


@unittest.skipIf(ui is None, 'PySide6 is not installed')
class ChangedSetup(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.app = QApplication.instance() or QApplication([])
        self.gui = gui = ui.ImpedanceGui()
        self.addCleanup(gui.deleteLater)
        self.material = self.folder/'material.csv'
        self.write_material(4)
        gui.layers = [self.slab(0.1), LayerConfig(0.05, False, str(self.material), '', 0.0),
                      LayerConfig(0, False, '', '', 0.0, is_sheet=True, sheet_resistance=377)]
        gui._refresh_layers()
        for name, value in dict(f_start='6', f_stop='10', f_step='1', angle_f_start='6', angle_f_stop='10',
                                angle_f_step='2', angle_step='40', ibc_batch_step='0.005',
                                ibc_batch_output_dir=str(self.folder)).items():
            getattr(gui, name + '_var').set(value)

    def write_material(self, eps):
        self.material.write_text('frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n'
                                 + ''.join(f'{f}e9,{eps},-0.4,1,0\n' for f in (1, 10, 20)))

    @staticmethod
    def slab(thickness, **ranges):
        return LayerConfig(thickness, False, '', '', 0.0, material_source='constant',
                           constant_eps_real=4.0, constant_eps_imag=-1.2, **ranges)

    def finish(self):
        end = time.monotonic() + 60
        while self.gui.job_is_running() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.005)
        self.app.processEvents()
        self.assertFalse(self.gui.job_is_running())

    def solve(self, mode, action):
        self.gui._select_mode(self.gui._mode_labels.index(mode))
        with patch.object(ui.messagebox, 'showerror') as error:
            action()
            self.finish()
        error.assert_not_called()
        self.assertEqual(self.notice(mode), '')

    def notice(self, mode):
        """What the page shows after another page was open."""
        for page in ('Material Mix', mode):
            self.gui._select_mode(self.gui._mode_labels.index(page))
        label = self.gui.analysis_panels[mode].notice
        self.assertEqual(label.isHidden(), not label.text())
        return label.text()

    def fields(self, mode, **changes):
        for name, value in changes.items():
            variable = getattr(self.gui, name + '_var')
            before = variable.get()
            with self.subTest(mode, **{name: value}):
                variable.set(value)
                self.assertEqual(self.notice(mode), CHANGED)
                variable.set(before)
                self.assertEqual(self.notice(mode), '')

    def layers(self, mode):
        """Layer changes show at once."""
        gui, text = self.gui, self.gui.analysis_panels[mode].notice.text
        first, second, sheet = gui.layers
        for layer, name, value in ((second, 'thickness_in', 0.06), (first, 'constant_eps_real', 5.0),
                                   (sheet, 'sheet_resistance', 300)):
            before = getattr(layer, name)
            with self.subTest(mode, name=name):
                setattr(layer, name, value)
                gui._refresh_layers()
                self.assertEqual(text(), CHANGED)
                setattr(layer, name, before)
                gui._refresh_layers()
                self.assertEqual(text(), '')
        first.inv_t_min_in, first.inv_t_max_in, first.inv_t_accuracy_in = 0.1, 0.2, 0.01
        first.tolerances = {'thickness': dict(bound=5)}
        gui._refresh_layers()
        self.assertEqual(text(), '')  # neither search ranges nor tolerance bounds were used
        self.write_material(5)
        self.assertEqual(self.notice(mode), CHANGED)
        self.write_material(4)
        self.assertEqual(self.notice(mode), '')
        gui.layers.pop()
        gui._refresh_layers()
        self.assertEqual(text(), CHANGED)

    def test_impedance(self):
        self.solve('Impedance', self.gui._compute_impedance)
        self.fields('Impedance', f_stop='12', f_step='', backing='air', uncertainty=True, ibc_refine_rows=False)
        self.gui.unc_t_pct_var.set('7')  # without tolerance cases
        self.gui.angle_f_stop_var.set('12')  # of another page
        self.assertEqual(self.notice('Impedance'), '')
        self.layers('Impedance')

    def test_off_angle(self):
        self.solve('Off Angle', self.gui._compute_off_angle)
        self.fields('Off Angle', angle_f_stop='12', angle_stop='60', angle_step='20', wave_pol='TE', angle_uncertainty=True)
        self.gui.f_stop_var.set('12')
        self.assertEqual(self.notice('Off Angle'), '')
        self.layers('Off Angle')

    def test_coating_check(self):
        self.solve('Impedance', self.gui._check_ghost_coating)
        self.fields('Impedance', f_stop='12', backing='air')
        self.gui.uncertainty_var.set(True)  # the check is nominal
        self.assertEqual(self.notice('Impedance'), '')
        self.layers('Impedance')

    def test_batch(self):
        self.solve('IBC Batch', self.gui._export_ibc_batch)
        self.fields('IBC Batch', f_stop='12', ibc_batch_stop='0.025', ibc_batch_layer='2. material.csv')
        self.fields('IBC Batch', ibc_batch_stop='1e30', ibc_batch_step='1e-40')  # endlessly many files
        self.gui.layers[0].thickness_in = 0.3  # the batch varies it
        self.gui.ibc_batch_output_dir_var.set('')
        self.gui._refresh_layers()
        self.assertEqual(self.notice('IBC Batch'), '')
        self.layers('IBC Batch')

    def test_the_file_offered_to_ghost(self):
        gui = self.gui
        self.solve('Impedance', gui._compute_impedance)
        with patch.object(ui.filedialog, 'asksaveasfilename', return_value=str(self.folder/'a.csv')):
            gui._export_run_csv('Impedance')
            self.finish()
        self.assertFalse(gui.exported_ibc_is_outdated())
        path, written = self.folder/'a.csv', (self.folder/'a.csv').read_bytes()
        self.assertFalse(gui.exported_file_has_changed())
        path.write_bytes(written.replace(b'8', b'9', 1))
        self.assertTrue(gui.exported_file_has_changed())
        path.unlink()
        self.assertTrue(gui.exported_file_has_changed())
        path.write_bytes(written)
        self.assertFalse(gui.exported_file_has_changed())
        gui.uncertainty_var.set(True)
        self.assertFalse(gui.exported_ibc_is_outdated())  # the file is nominal
        for name, value in dict(f_stop='12', f_start='', backing='air', ibc_refine_rows=False).items():
            variable = getattr(gui, name + '_var')
            before = variable.get()
            variable.set(value)
            self.assertTrue(gui.exported_ibc_is_outdated(), name)
            variable.set(before)
        gui.layers[0].thickness_in = 0.2
        self.assertTrue(gui.exported_ibc_is_outdated())

        gui.ibc_batch_layer_var.set(gui._thickness_layer_choices()[0][1])
        self.solve('IBC Batch', gui._export_ibc_batch)
        gui._use_batch_result(gui.analysis_panels['IBC Batch'].result, 2)
        self.finish()
        self.assertFalse(gui.exported_ibc_is_outdated())
        gui.layers[0].thickness_in = 0.3
        gui.ibc_batch_layer_var.set('2. material.csv')
        self.assertFalse(gui.exported_ibc_is_outdated())
        gui.layers[1].thickness_in = 0.06
        self.assertTrue(gui.exported_ibc_is_outdated())
        gui._publish_nominal_artifact('material', self.material)
        self.assertFalse(gui.exported_ibc_is_outdated())

    def test_a_material_file_with_its_old_time_and_size(self):
        """The pages and the handoff read the file itself. On Windows, a file that is
        written twice within some 16 ms keeps its time, and it always keeps that of its creation."""
        gui, state, look_up = self.gui, os.stat(self.material), os.stat
        self.solve('Impedance', gui._compute_impedance)
        with patch.object(ui.filedialog, 'asksaveasfilename', return_value=str(self.folder/'a.csv')):
            gui._export_run_csv('Impedance')
            self.finish()
        with patch.object(os, 'stat', lambda path, *args, **options: state if str(path) == str(self.material)
                          else look_up(path, *args, **options)):
            for eps, outdated in ((4, False), (5, True), (4, False)):
                self.write_material(eps)
                self.assertEqual(self.notice('Impedance'), CHANGED * outdated)
                self.assertEqual(gui.exported_ibc_is_outdated(), outdated)

    def test_thickness_study_of_a_changed_material_file(self):
        gui, page = self.gui, self.gui.thickness_tab
        gui.layers[0].inv_t_min_in, gui.layers[0].inv_t_max_in, gui.layers[0].inv_t_accuracy_in = 0.1, 0.12, 0.01

        def shown():
            for mode in ('Material Mix', 'Thickness'):
                gui._select_mode(gui._mode_labels.index(mode))
            return not page.notice.isHidden()

        shown()
        page.run()
        self.finish()
        self.assertIsNotNone(page.result)
        self.assertFalse(shown())
        self.write_material(9)
        self.assertTrue(shown())
        self.write_material(4)
        self.assertFalse(shown())
        solve = thickness_ui.run_thickness_envelopes

        def changed_meanwhile(*args, **kwargs):
            self.write_material(9)
            return solve(*args, **kwargs)

        with patch.object(thickness_ui, 'run_thickness_envelopes', changed_meanwhile):
            page.run()
            self.finish()
        self.assertTrue(shown())

    def return_to_window(self):
        self.app.sendEvent(self.gui, QEvent(QEvent.WindowActivate))

    def test_inverse_design_candidates(self):
        gui = self.gui
        gui.layers = [LayerConfig(0.1, False, str(self.material), '', 0.0, inv_t_min_in=0.1, inv_t_max_in=0.2,
                                  inv_t_accuracy_in=0.05, tolerances={'thickness': dict(bound=5)}), self.slab(0.02)]
        gui._refresh_layers()
        gui.inv_angle_step_var.set('30')
        gui.show()

        def shown():
            """What Results says after Setup was open, and that Apply agrees."""
            for page in (0, 1):
                gui.inverse_workspace_tabs.setCurrentIndex(page)
            with patch.object(ui.messagebox, 'showerror') as refused:
                gui._apply_inverse_candidate()
            self.assertEqual(refused.called, not gui.inv_notice.isHidden())
            self.assertEqual(gui.inv_notice.text(), CHANGED)
            return not gui.inv_notice.isHidden()

        def check(changes, expected):
            for name, value in changes.items():
                variable = getattr(gui, name + '_var')
                before = variable.get()
                with self.subTest(gui.inv_score_mode_var.get(), **{name: value}):
                    variable.set(value)
                    self.assertEqual(shown(), expected)
                    variable.set(before)
                    self.assertFalse(shown())

        def run():
            gui._select_mode(gui._mode_labels.index('Inverse Design'))
            with patch.object(ui.messagebox, 'showerror') as error:
                gui._run_inverse_design()
                self.finish()
            error.assert_not_called()
            self.assertFalse(shown())

        self.assertTrue(gui.inv_notice.isHidden())
        run()
        check(dict(inv_target_stop='11', inv_target_step='', inv_angle_stop='40', inv_wave_pol='TM',
                   inv_requirement_db='-12', inv_unc_eps_pct='7', inv_uncertainty=False,
                   inv_score_mode=ui.INVERSE_SCORE_MODE_OPTIONS[0]), True)
        # Neither how many are kept nor what the plots show changes the candidates.
        check(dict(inv_top_n='', inv_percentile='20', inv_freq_list='9', f_stop='12'), False)
        gui.inv_target_db.setValue(-20)
        gui.inv_results_list.setCurrentRow(1)
        self.assertFalse(shown())
        first, second = gui.layers
        for layer, name, value, expected in ((first, 'inv_t_max_in', 0.3, True), (first, 'inv_t_accuracy_in', 0.025, True),
                                             (second, 'thickness_in', 0.03, True), (second, 'constant_eps_real', 5.0, True),
                                             (first, 'thickness_in', 0.15, False), (first, 'tolerances', {}, False)):
            before = getattr(layer, name)
            with self.subTest(name=name):
                setattr(layer, name, value)
                self.assertEqual(shown(), expected)
                setattr(layer, name, before)
                self.assertFalse(shown())
        gui.inv_score_mode_var.set(ui.INVERSE_SCORE_YIELD)
        self.assertTrue(shown())
        run()
        first.tolerances['thickness']['bound'] = 6
        self.assertTrue(shown())
        first.tolerances['thickness']['bound'] = 5
        self.assertFalse(shown())
        self.write_material(5)
        self.return_to_window()  # Results stays open
        self.assertFalse(gui.inv_notice.isHidden())
        run()
        self.material.unlink()
        self.assertTrue(shown())
        gui._apply_project_state(gui._collect_project_state())
        self.assertTrue(gui.inv_notice.isHidden())

    def test_material_mix_of_a_changed_file(self):
        gui, other, target = self.gui, self.folder/'other.csv', self.folder/'target.csv'
        other.write_bytes(self.material.read_bytes())
        target.write_bytes(self.material.read_bytes())
        gui.show()
        gui._select_mode(gui._mode_labels.index('Material Mix'))
        gui.mix_components = [dict(file=str(path), parts=50.0, density=0.0, units='volume_percent')
                              for path in (self.material, other)]
        for name, value in dict(target_start='2', max_evals='4', prop_source=ui.MIX_PROP_SOURCE_OPTIONS[1],
                                prop_file=str(target)).items():
            getattr(gui, f'mix_{name}_var').set(value)
        for objective, run, uses_target in ((ui.MIX_OBJECTIVE_FORWARD, gui._preview_mix, False),
                                            (ui.MIX_OBJECTIVE_PROPERTY, gui._run_mix_design, True),
                                            (ui.MIX_OBJECTIVE_PERFORMANCE, gui._run_mix_design, False)):
            gui.mix_objective_var.set(objective)
            with patch.object(ui.messagebox, 'showerror') as error:
                run()
                self.finish()
            error.assert_not_called()
            self.assertTrue(gui.mix_notice.isHidden())
            for path, used in ((self.material, True), (other, True), (target, uses_target)):
                with self.subTest(objective, path=path.name):
                    written = path.read_bytes()
                    for change in (lambda: path.write_bytes(written.replace(b'4', b'5')), path.unlink):
                        change()
                        self.return_to_window()
                        self.assertEqual(gui.mix_notice.isHidden(), not used)
                        path.write_bytes(written)
                        self.return_to_window()
                        self.assertTrue(gui.mix_notice.isHidden())
        self.assertEqual(gui.mix_notice.text(), CHANGED)
        self.write_material(5)
        self.return_to_window()
        self.assertFalse(gui.mix_notice.isHidden())
        gui.mix_thickness_var.set('0.2')  # empties the results
        self.assertTrue(gui.mix_notice.isHidden())

    def test_returning_to_freddy_as_a_tab_of_another_window(self):
        """As in GRIM: material files are read again on a return, but only while FREDDY is open."""
        window, gui = QTabWidget(), self.gui
        self.addCleanup(window.deleteLater)
        window.addTab(gui, 'FREDDY')
        window.addTab(QWidget(), 'Plotting')
        window.show()
        self.solve('Impedance', gui._compute_impedance)
        notice = gui.analysis_panels['Impedance'].notice
        for eps, expected in ((5, CHANGED), (4, '')):
            self.write_material(eps)
            self.app.sendEvent(window, QEvent(QEvent.WindowActivate))
            self.assertEqual(notice.text(), expected)
        for eps, expected in ((5, CHANGED), (4, '')):
            window.setCurrentIndex(1)
            self.write_material(eps)
            with patch.object(analysis_workflow, '_file_contents') as read:
                for receiver in (window, gui):
                    self.app.sendEvent(receiver, QEvent(QEvent.WindowActivate))
            read.assert_not_called()
            window.setCurrentIndex(0)
            self.assertEqual(notice.text(), expected)

    def test_a_run_of_an_earlier_project_stays_out_of_the_next(self):
        gui, path = self.gui, self.folder/'next.json'
        state = gui._collect_project_state()
        state['layers'][0]['thickness_in'] = 0.2
        release = threading.Event()
        solve = ui.refine_stack_rows

        def slow(*args, **kwargs):
            release.wait(30)
            return solve(*args, **kwargs)

        gui._select_mode(gui._mode_labels.index('Impedance'))
        with patch.object(ui, 'refine_stack_rows', slow), patch.object(ui.messagebox, 'showerror') as error:
            gui._compute_impedance()
            self.assertTrue(gui.job_is_running())
            gui._apply_project_state(state)
            release.set()
            self.finish()
        error.assert_not_called()
        self.assertEqual(gui.layers[0].thickness_in, 0.2)
        self.assertIsNone(gui.analysis_panels['Impedance'].result)
        self.assertIn('Its result is not shown', gui.status_var.get())
        self.solve('Impedance', gui._compute_impedance)
        self.assertIsNotNone(gui.analysis_panels['Impedance'].result)

    def test_loading_a_project_stops_a_search(self):
        gui, seen = self.gui, []
        state = gui._collect_project_state()

        def endless():
            while not gui._mix_stop_event.wait(0.01):
                pass
            seen.append('stopped')
            raise ui.StopMixSearch('Stopped.')

        gui._mix_stop_event.clear()
        gui._run_background_task('Material Mix', endless, seen.append, 'Error')
        gui._apply_project_state(state)
        self.finish()
        self.assertEqual(seen, ['stopped'])

    def test_a_changed_recipe_removes_its_curves(self):
        gui = self.gui
        gui._select_mode(gui._mode_labels.index('Material Mix'))
        gui.mix_target_start_var.set('2')
        gui.mix_components = [dict(file=str(self.material), parts=60.0, density=0.0, units='volume_percent'),
                              dict(file=str(self.material), parts=40.0, density=0.0, units='volume_percent')]
        gui._preview_mix()
        self.finish()
        lines = lambda: sum(len(axis.lines) for axis in gui.fig.axes)
        self.assertIsNotNone(gui.mix_preview)
        self.assertGreater(lines(), 0)
        gui.mix_thickness_var.set('0.2')
        self.app.processEvents()
        self.assertIsNone(gui.mix_preview)
        self.assertEqual(lines(), 0)

    def test_particles_in_the_layer_plane_stay_limited_to_normal_incidence(self):
        gui, path = self.gui, self.folder/'flakes.csv'
        gui._select_mode(gui._mode_labels.index('Material Mix'))
        gui.mix_target_start_var.set('2')
        gui.mix_rule_var.set('maxwell-garnett')
        parts = dict(parts=50.0, density=0.0, units='volume_percent', file=str(self.material))
        for orientation, limited in (('in-plane', True), ('random', False)):
            with self.subTest(orientation), patch.object(ui.messagebox, 'showwarning') as warning, \
                    patch.object(ui.filedialog, 'asksaveasfilename', return_value=str(path)):
                gui.mix_components = [parts, dict(parts, shape='flake', aspect=20.0, orientation=orientation)]
                gui._preview_mix()
                for action in (gui._export_mix_material, gui._apply_mix_as_layer):
                    warning.reset_mock()
                    action()
                    self.assertEqual(warning.called, limited)
                    if limited:
                        self.assertIn('normal incidence only', warning.call_args[0][1])
                    self.assertEqual(bool(gui.exported_limit), limited)
                layer = gui._load_layers()[-1]
                ui.compute_angle_metrics_many([10.0], 0.0, [layer], 'tm')
                if limited:
                    with self.assertRaisesRegex(ValueError, 'TE'):
                        ui.compute_angle_metrics_many([10.0], 60.0, [layer], 'tm')
                else:
                    ui.compute_angle_metrics_many([10.0], 60.0, [layer], 'tm')
        gui._publish_nominal_artifact('material', path)
        self.assertEqual(gui.exported_limit, '')

    def test_the_verification_keeps_its_own_samples_and_seed(self):
        gui = self.gui
        gui.robust_settings.restore(dict(samples=16, seed=42, repeats=2, levels=1))
        gui.verification_sampling = dict(samples=32, seed=40)
        state = json.loads(json.dumps(gui._collect_project_state()))
        for sampling, expected in ((dict(samples=32, seed=40), ('32', '40')), (None, ('16', '42'))):
            other = ui.ImpedanceGui()
            self.addCleanup(other.deleteLater)
            if sampling is None:
                state.pop('verification_sampling')
            other._apply_project_state(state)
            stored = other.robust_settings.stored_values()
            self.assertEqual((stored['samples'], stored['seed']), (16, 42))
            fields = VerificationDialog(other).fields
            self.assertEqual((fields['samples'].text(), fields['seed'].text()), expected)

    def test_a_batch_comparison_names_the_stack_of_each_file(self):
        self.solve('IBC Batch', self.gui._export_ibc_batch)
        panel, path = self.gui.analysis_panels['IBC Batch'], self.folder/'comparison.csv'
        with patch.object(QFileDialog, 'getSaveFileName', return_value=(str(path), '')):
            panel.export_comparison()
            self.finish()
        with path.open(encoding='utf-8-sig', newline='') as stream:
            stacks = [row['stack_at_run'].split('\n') for row in csv.DictReader(stream)]
        self.assertEqual([stack[0].split(';')[0] for stack in stacks],
                         ['Layer 1: 0.015 in', 'Layer 1: 0.02 in', 'Layer 1: 0.025 in', 'Layer 1: 0.03 in'])
        self.assertEqual({stack[1].split(';')[0] for stack in stacks}, {'Layer 2: 0.05 in'})
        with patch.object(QMessageBox, 'information') as details:
            panel.show_details()
        self.assertIn('Layer 1: 0.015–0.03 in; Constant', details.call_args[0][2])

    def test_every_candidate_stays_usable_after_one_is_applied(self):
        gui = self.gui
        gui.layers = [self.slab(0.1, inv_t_min_in=0.1, inv_t_max_in=0.3, inv_t_accuracy_in=0.05), self.slab(0.02),
                      LayerConfig(0, False, '', '', 0.0, is_sheet=True, sheet_resistance=377,
                                  inv_rs_min=200, inv_rs_max=400, inv_rs_accuracy=100)]
        gui.layers[0].tolerances = {'thickness': dict(bound=1)}
        gui._refresh_layers()
        gui.inv_uncertainty_var.set(False)
        gui.inv_angle_stop_var.set('0')
        gui.inv_top_n_var.set('4')
        gui._select_mode(gui._mode_labels.index('Inverse Design'))
        with patch.object(ui.messagebox, 'showerror') as error, patch.object(QMessageBox, 'warning') as warning:
            gui._run_inverse_design()
            self.finish()
            gui._open_inverse_verification()
            dialog = gui._inverse_verification_dialog
            self.addCleanup(dialog.close)
            for key, value in dict(samples='16', seed='7', repeats='2', levels='1').items():
                dialog.fields[key].setText(value)
            dialog.run()
            self.finish()
            self.assertEqual(gui.verification_sampling, dict(samples=16, seed=7))
            self.assertEqual(dialog.result['yield_seeds'], [9, 10])
            for row, candidate in enumerate(gui.inverse_candidates):
                gui.inv_results_list.setCurrentRow(row)
                gui._apply_inverse_candidate()
                self.assertEqual(gui.layers[0].thickness_in, candidate.thickness_in[0])
                self.assertEqual(gui.layers[2].sheet_resistance, candidate.sheet_resistance_ohm[2])
                saved = self.folder/f'{row}.json'
                with patch.object(QFileDialog, 'getSaveFileName', return_value=(str(saved), '')):
                    gui._save_inverse_candidate()
                self.assertTrue(saved.is_file())
                dialog.table.selectRow(row)
                dialog.select_candidate()
            dialog.run()
            self.finish()
            error.assert_not_called()
            warning.assert_not_called()
            gui.layers[0].tolerances['thickness']['bound'] = 2
            dialog.select_candidate()
            self.assertIn('tolerance bounds changed', error.call_args[0][1])
            for layer, name, value in ((gui.layers[1], 'thickness_in', 0.03), (gui.layers[0], 'inv_t_max_in', 0.4)):
                before = getattr(layer, name)
                setattr(layer, name, value)
                error.reset_mock()
                gui._apply_inverse_candidate()
                self.assertIn('Analyze the updated setup', error.call_args[0][1])
                setattr(layer, name, before)


if __name__ == '__main__':
    unittest.main()
