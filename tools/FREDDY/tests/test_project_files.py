"""A project loads as it was saved, or it is refused and the window stays as it is."""
import json
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

try:
    from PySide6.QtWidgets import QApplication
    from ibc import ui
    from ibc.compute import LayerConfig
    from ibc.io import load_project_file, save_project_file
except ImportError:
    ui = None

MISSING = object()


@unittest.skipIf(ui is None, 'PySide6 is not installed')
class ProjectFiles(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name).resolve()/'coating.json'  # as FREDDY names it after loading
        self.app = QApplication.instance() or QApplication([])
        self.gui = gui = ui.ImpedanceGui()
        self.addCleanup(gui.deleteLater)
        a, b = (str(self.path.with_name(name)) for name in ('a.csv', 'b.csv'))
        for name in (a, b):
            Path(name).write_text('frequency_ghz,eps_real,eps_imag,mu_real,mu_imag\n1,3,-0.1,1,0\n30,3,-0.1,1,0\n')
        thickness = dict(bound=2.0, units='%', distribution='Uniform', group='press', loading=0.5)
        gui.layers = [
            LayerConfig(0.1, True, a, b, 90.0, tolerances=dict(thickness=thickness)),
            LayerConfig(0, False, '', '', 0.0, is_sheet=True, sheet_resistance=377.0),
            LayerConfig(0.2, False, '', '', 0.0, material_source='constant', constant_eps_real=4.0, constant_eps_imag=-1.0),
        ]
        gui.mix_components = [gui._coerce_mix_component(recipe) for recipe in (
            dict(file=a, parts=80, min=10, max=30, density=1),
            dict(file=b, parts=20, min=5, max=60, density=4, shape='flake', aspect=12, orientation='in-plane'))]
        gui._refresh_layers()
        gui.robust_settings.restore(dict(samples=32, seed=7, repeats=3, levels=1))
        gui.verification_sampling = dict(samples=128, seed=8)
        gui.analysis_panels['Impedance'].color_scale.limits = {'metal_loss_db': (-30.0, 0.0)}
        for name, value in dict(f_start='6', output=a, angle_output=b, ibc_batch_output_dir=str(self.path.parent),
                                wave_pol='TE', mix_rule=ui.MIX_RULE_LABEL_OPTIONS[1],
                                ibc_batch_layer=gui._thickness_layer_choices()[1][1]).items():
            getattr(gui, name + '_var').set(value)
        self.saved = gui._collect_project_state()

    def load(self, *change):
        """Save the project, change one entry of the file and open it."""
        save_project_file(self.path, self.saved)
        file = json.loads(self.path.read_text(encoding='utf-8'))
        if change:
            *parents, name, value = change
            entry = file['state']
            for parent in parents:
                entry = entry[parent]
            if value is MISSING:
                del entry[name]
            else:
                entry[name] = value
        self.path.write_text(json.dumps(file), encoding='utf-8')
        self.gui._apply_project_state(load_project_file(self.path))
        return self.gui._collect_project_state()

    def test_a_project_comes_back_as_it_was_saved(self):
        self.gui.layers, self.gui.mix_components = [], []
        self.gui.f_start_var.set('9')
        self.assertEqual(json.loads(json.dumps(self.load())), json.loads(json.dumps(self.saved)))

    def test_a_damaged_project_is_refused(self):
        bulk, sheet, recipe = ('layers', 0), ('layers', 1), ('mixes', 'components', 1)
        spec = (*bulk, 'tolerances', 'thickness')
        for change, message in (
            ((*bulk, 'anisotropic', 'false'), 'Layer 1: anisotropic must be true or false'),
            ((*sheet, 'is_sheet', 'true'), 'Layer 2: is_sheet must be true or false'),
            ((*bulk, 'polarisation_deg', 0), 'Layer 1: "polarisation_deg" is not an entry'),
            ((*bulk, 'polarization_deg', MISSING), 'Layer 1: polarization_deg is missing'),
            ((*bulk, 'thickness_in', True), 'Layer 1: invalid thickness_in'),
            ((*bulk, 'file_90deg', None), 'file_90deg must be text'),
            ((*spec, 'bound', MISSING), 'Layer 1, tolerance thickness: bound is missing'),
            ((*spec, 'bounds', 2.0), 'Layer 1, tolerance thickness: "bounds" is not an entry'),
            ((*recipe, 'units', 'volume_percenx'), 'Mix component 2: units must be'),
            ((*recipe, 'max', MISSING), 'Mix component 2: max is missing'),
            ((*recipe, 'shape', MISSING), 'Mix component 2: shape is missing'),
            (('controls', 'uncertainty', 'yes'), 'uncertainty must be true or false'),
            (('controls', 'f_begin', '2'), '"f_begin" is not an entry'),
            (('controls', 'f_stop', None), 'f_stop must be text'),
            (('controls', 'inv_freq_mode', 'Band'), 'inv_freq_mode: "Band" is not one of the choices'),
            (('controls', 'ibc_batch_layer', '2. b.csv'), 'not a material layer of the stack'),
            (('mixes', MISSING), 'mixes is missing'),
            (('tolerance_setup', 'f_stop', MISSING), 'Thickness setup: f_stop is missing'),
            (('robust_setup', 'seeds', 1), 'robust_setup: "seeds" is not an entry'),
            (('verification_sampling', 'seed', MISSING), 'verification_sampling: seed is missing'),
            (('color_scales', 'Impedence', {}), 'Color scales: "Impedence" is not an entry'),
            (('color_scales', 'Impedance', 'metal_loss_db', [-30, True]), r'expected \[min, max\]'),
        ):
            with self.subTest(change=change):
                with self.assertRaisesRegex(ValueError, message):
                    self.load(*change)
                self.assertEqual(self.gui._collect_project_state(), self.saved)

    def test_a_missing_setting_does_not_come_from_the_project_before(self):
        self.assertEqual(self.load('controls', 'f_start', MISSING)['controls']['f_start'],
                         ui.ImpedanceGui().f_start_var.get())

    def test_older_projects_still_open(self):
        opened = self.load('mixes', 'components', 0, 'units', MISSING)['mixes']['components'][0]
        self.assertEqual((opened['min'], opened['max']), (0, 100))
        self.assertEqual(self.load('controls', 'heatmap_metric', 'x'), self.load('controls', 'thk_layer', '1. a.csv'))


if __name__ == '__main__':
    unittest.main()
