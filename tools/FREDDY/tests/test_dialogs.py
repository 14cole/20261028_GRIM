"""Every dialog of FREDDY's window opens, for a new part and for Edit."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox
    from ibc import ui
    from ibc.converter_dialog import FileConverterDialog
    from ibc.material_tools import MaterialToolsDialog
    from ibc.tolerance_ui import BoundsDialog
    from ibc.ui_dialogs import LayerDialog, MixComponentDialog, SheetDialog
except ImportError:
    ui = None


@unittest.skipIf(ui is None, 'PySide6 is not installed')
class Dialogs(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        self.gui = ui.ImpedanceGui()
        self.addCleanup(self.gui.deleteLater)
        self.gui.layers = []

    def open(self, action, kind, fill=None):
        """Run `action`; fill the dialog that it opens and press OK, or cancel it."""
        opened, failures = [], []

        def exec_(dialog):
            opened.append(type(dialog))
            if fill is None:
                dialog.reject()
                return
            try:
                fill(dialog)
            except Exception as exc:  # Qt would only print it
                failures.append(exc)
            dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        with patch.object(QDialog, 'exec', exec_), patch.object(ui.messagebox, 'showerror') as error, \
                patch.object(ui.messagebox, 'showwarning') as warning:
            action()
        if failures:
            raise failures[0]
        self.assertEqual(opened, [kind])
        self.assertEqual((error.call_args, warning.call_args), (None, None))

    def test_layer(self):
        def new(dialog):
            dialog.source_var.set('Constant εr / μr (all frequencies)')
            for (key, var), value in zip(dialog.constant_vars.items(), ('4', '-0.4', '1.5', '-0.2')):
                var.set(value)
            dialog.thickness_var.set('0.1')
            dialog.range_controls.toggle.setChecked(True)
            for field, value in zip(dialog.range_controls.fields, ('0.05', '0.2', '0.01')):
                field.setText(value)

        def edit(dialog):
            self.assertTrue(dialog.range_controls.toggle.isChecked())
            self.assertEqual([float(field.text()) for field in dialog.range_controls.fields], [0.05, 0.2, 0.01])
            dialog.thickness_var.set('0.15')
        self.open(self.gui.layer_add_btn.click, LayerDialog)
        self.assertEqual(self.gui.layers, [])
        self.open(self.gui.layer_add_btn.click, LayerDialog, new)
        self.gui.layer_list.setCurrentRow(0)
        self.open(self.gui.layer_edit_btn.click, LayerDialog, edit)
        layer, = self.gui.layers
        self.assertEqual((layer.thickness_in, layer.constant_eps_real, layer.constant_eps_imag, layer.constant_mu_real,
                          layer.constant_mu_imag, layer.inv_t_min_in, layer.inv_t_max_in, layer.inv_t_accuracy_in),
                         (0.15, 4.0, -0.4, 1.5, -0.2, 0.05, 0.2, 0.01))

    def test_sheet(self):
        def new(dialog):
            dialog.rs_var.set('377')

        def edit(dialog):
            self.assertEqual(float(dialog.rs_var.get()), 377.0)
            dialog.range_controls.toggle.setChecked(True)
            for field, value in zip(dialog.range_controls.fields, ('100', '500', '50')):
                field.setText(value)
        self.open(self.gui.layer_add_sheet_btn.click, SheetDialog)
        self.open(self.gui.layer_add_sheet_btn.click, SheetDialog, new)
        self.gui.layer_list.setCurrentRow(0)
        self.open(self.gui.layer_edit_btn.click, SheetDialog, edit)
        sheet, = self.gui.layers
        self.assertEqual((sheet.is_sheet, sheet.sheet_resistance, sheet.inv_rs_min, sheet.inv_rs_max, sheet.inv_rs_accuracy),
                         (True, 377.0, 100.0, 500.0, 50.0))

    def test_mix_component(self):
        with tempfile.TemporaryDirectory() as folder:
            material = Path(folder)/'material.csv'
            material.write_text('frequency_hz,eps_real,eps_imag,mu_real,mu_imag\n1e9,4,-0.4,1,0\n2e9,4,-0.4,1,0\n')
            self.open(self.gui._add_mix_component, MixComponentDialog, lambda dialog: dialog.file_var.set(str(material)))
            self.gui.mix_list.setCurrentRow(0)
            self.open(self.gui._edit_mix_component, MixComponentDialog, lambda dialog: None)
        self.assertEqual(len(self.gui.mix_components), 1)

    def test_ok_without_a_change_keeps_every_digit(self):
        layer = ui.LayerConfig(0.1234567891, False, '', '', 0.0, material_source='constant',
                               constant_eps_real=3.123456789, constant_eps_imag=-1.23456789e-7,
                               constant_mu_real=1.000000123, constant_mu_imag=-0.012345678,
                               inv_t_min_in=0.1000001234, inv_t_max_in=0.1000009876, inv_t_accuracy_in=1.234567891e-7)
        sheet = ui.LayerConfig(0.0, False, '', '', 0.0, is_sheet=True, sheet_resistance=376.730313668,
                               inv_rs_min=376.7301234, inv_rs_max=376.7309876, inv_rs_accuracy=1.23456789e-4)
        self.gui.layers = [layer, sheet]
        self.gui._refresh_layers()
        for row, kind in enumerate((LayerDialog, SheetDialog)):
            self.gui.layer_list.setCurrentRow(row)
            self.open(self.gui.layer_edit_btn.click, kind, lambda dialog: None)
        self.assertEqual(self.gui.layers, [layer, sheet])
        component = dict(file='', parts=33.33333333, min=1.23456789, max=98.7654321, density=7.87401234,
                         units='volume_percent', shape='flake', aspect=12.3456789, orientation='random')
        dialog = MixComponentDialog(None, component)
        self.addCleanup(dialog.deleteLater)
        for name in ('parts', 'min', 'max', 'density', 'aspect'):
            self.assertEqual(float(getattr(dialog, name + '_var').get()), component[name], name)
        self.assertEqual(SheetDialog(None, ui.LayerConfig(0.0, False, '', '', 0.0, is_sheet=True,
                                                          sheet_resistance=377.0)).rs_var.get(), '377')

    def test_the_others(self):
        self.gui.layers = [ui.LayerConfig(0.1, False, '', '', 0.0, material_source='constant', constant_eps_real=4.0)]
        for action, kind in ((self.gui._edit_inverse_layers, QDialog), (self.gui.robust_settings.edit_bounds, BoundsDialog),
                             (self.gui._open_file_converter, FileConverterDialog),
                             (self.gui._open_material_tools, MaterialToolsDialog)):
            self.open(action, kind)


if __name__ == '__main__':
    unittest.main()
