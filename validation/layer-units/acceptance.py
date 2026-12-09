"""Exercise drawing-unit thickness and the post-solve view through the Qt interface."""
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QDialog, QDoubleSpinBox, QFileDialog, QMessageBox


def choose(combo, key):
    index = combo.findData(key)
    assert index >= 0, key
    combo.setCurrentIndex(index)


def solve_model(directory, units):
    from ghost_backend.ui.app import GhostWorkspace
    from ghost_backend.io.grim import compute_dbke_from_linear, load_grim_npz

    # Exactly the same physical strip in both coordinate systems.
    scale = .0254 if units == 'meters' else 1.
    half_length = 2.0 * scale
    thickness = .015625 * scale
    directory.mkdir(parents=True)
    source = directory / 'source.geo'
    source.write_text(f'''Title: Unit verification
Segment: "Thin film" 1
properties: 1 64 10 0 0
{-half_length!r} 0 {half_length!r} 0
IBCS_Resistances:
10 thin_dielectric {thickness!r} 1
Dielectrics:
1 3.0 -0.02 1.0 0
''', encoding='utf-8')
    workspace = GhostWorkspace()
    workspace.resize(1250, 850)
    workspace.show()
    geo = workspace.geometry_tab
    solver = workspace.solver_tab
    geo.cmb_geometry_units.setCurrentText(units)
    assert solver.cmb_units.currentText() == units
    with patch.object(QFileDialog, 'getOpenFileName', return_value=(str(source), '')), \
         patch.object(QMessageBox, 'information', return_value=QMessageBox.Ok):
        assert geo.load_geo()
    item = geo.table_ibc.item(0, 2)
    suffix = 'm' if units == 'meters' else 'in'
    assert f'({suffix})' in geo.table_ibc.horizontalHeaderItem(2).text()

    editor = []
    def cancel_thin_layer_dialog(dialog):
        spin = dialog.findChild(QDoubleSpinBox)
        editor.append((spin.suffix(), spin.value()))
        return QDialog.Rejected
    with patch.object(QDialog, 'exec', cancel_thin_layer_dialog):
        geo.action_thin_layer_add.trigger()
    displayed_suffix, displayed_thickness = editor[0]
    assert displayed_suffix.strip() == suffix
    np.testing.assert_allclose(displayed_thickness * (.0254 if units == 'inches' else 1), .001)

    assert float(item.text()) == thickness, (units, item.text(), thickness)
    other_units = 'inches' if units == 'meters' else 'meters'
    solver.cmb_units.setCurrentText(other_units)
    assert geo.geometry_units() == other_units
    assert float(geo.table_ibc.item(0, 2).text()) == thickness
    assert not geo.is_dirty()
    geo.cmb_geometry_units.setCurrentText(units)
    assert solver.cmb_units.currentText() == units
    item = geo.table_ibc.item(0, 2)
    item.setText(repr(thickness * 2))
    saved = directory / 'edited.geo'
    with patch.object(QFileDialog, 'getSaveFileName', return_value=(str(saved), '*.geo')), \
         patch.object(QMessageBox, 'information', return_value=QMessageBox.Ok):
        assert geo.save_geo()
    material, = [line for line in saved.read_text().splitlines() if 'thin_dielectric' in line]
    assert float(material.split()[2]) == thickness * 2, (units, material)
    with patch.object(QFileDialog, 'getOpenFileName', return_value=(str(source), '')), \
         patch.object(QMessageBox, 'information', return_value=QMessageBox.Ok):
        assert geo.load_geo()
    assert float(geo.table_ibc.item(0, 2).text()) == thickness

    workspace.setCurrentWidget(solver)
    solver.btn_use_tab.click()
    choose(solver.cmb_mesh_workflow, 'single')
    solver.cmb_freq_mode.setCurrentIndex(0)
    solver.edit_freq_list.setText('1.1, 1.3')
    solver.cmb_elev_mode.setCurrentIndex(0)
    solver.edit_elev_list.setText('0, 30, 75, 110')
    output = directory / 'actual.grim'
    solver.edit_output.setText(str(output))
    solver.chk_export_after_solve.setChecked(True)
    loop = QEventLoop()
    timeout = QTimer(singleShot=True)
    timeout.timeout.connect(loop.quit)
    with patch.object(QMessageBox, 'critical') as errors, patch.object(QMessageBox, 'warning') as warnings:
        solver.btn_run.click()
        assert solver._solve_thread, (errors.call_args, warnings.call_args)
        solver._solve_thread.finished.connect(loop.quit)
        timeout.start(90000)
        loop.exec()
        assert timeout.isActive(), solver.lbl_status.text()
        timeout.stop()
        errors.assert_not_called()
    assert solver.last_result is not None and output.is_file(), solver.lbl_status.text()
    assert not hasattr(solver, 'result_table_model')
    assert not hasattr(solver, 'table_results')
    with load_grim_npz(str(output)) as data:
        fields = data['rcs_amp_real'] + 1j * data['rcs_amp_imag']
        assert np.isfinite(fields).all() and fields.shape == (4, 1, 2, 2) and np.max(abs(fields)) > 0
        axes = {line.get_label(): line for line in solver.canvas.ax.lines}
        check = []
        for fi, freq in enumerate(data['frequencies']):
            for pi, pol in enumerate(data['polarizations']):
                line = axes.pop(f'{freq:g} GHz, {pol}')
                np.testing.assert_array_equal(line.get_xdata(), data['azimuths'])
                values = [compute_dbke_from_linear(v,freq) for v in data['rcs_power'][:,0,fi,pi]]
                np.testing.assert_allclose(line.get_ydata(), values, rtol=0, atol=2e-5)
                check.append(line.get_label())
        assert not axes
        print(units, len(check), 'plot lines, export shape', fields.shape, flush=True)
    workspace.close()
    QApplication.processEvents()
    return fields


def main():
    root, out = map(lambda arg: Path(arg).resolve(), sys.argv[1:3])
    sys.path[:0] = [str(root / 'tools/GHOST'), str(root)]
    app = QApplication.instance() or QApplication([])
    a = solve_model(out / 'meters', 'meters')
    b = solve_model(out / 'inches', 'inches')
    rel = np.max(np.abs(a-b), axis=(0,1,2)) / np.max(np.abs(a), axis=(0,1,2))
    assert np.max(rel) < 1.e-11, rel
    print('Worst meter/inch difference by polarization relative to peak:', rel, flush=True)
    assert app


if __name__ == '__main__':
    main()
