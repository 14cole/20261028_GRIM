"""Real BoR export and both boundary-density views on the same plotting surface."""
from pathlib import Path
import sys
from unittest.mock import patch

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox
import numpy as np


def run_worker(tab, action, thread_name):
    loop = QEventLoop()
    timer = QTimer(singleShot=True)
    timer.timeout.connect(loop.quit)
    with patch.object(QMessageBox, 'critical') as error, patch.object(QMessageBox, 'warning') as warning:
        action.click()
        thread = getattr(tab, thread_name)
        assert thread, (error.call_args, warning.call_args)
        thread.finished.connect(loop.quit)
        timer.start(90000)
        loop.exec()
        assert timer.isActive(), tab.lbl_status.text()
        timer.stop()
        error.assert_not_called()


def main():
    product = Path(sys.argv[1]).resolve()
    results = Path(sys.argv[2]).resolve()
    results.mkdir(parents=True,exist_ok=True)
    sys.path[:0] = [str(product/'tools/GHOST'), str(product)]
    from ghost_backend.ui.solver import SolverTab
    from ghost_backend.io.grim import load_grim_npz

    geometries = product/'tools/GHOST/ghost_backend/geometry/geometries'
    app = QApplication.instance() or QApplication([])
    tab = SolverTab()
    tab.resize(1220,820)
    tab.show()
    assert not hasattr(tab, 'table_results')
    tab.cmb_freq_mode.setCurrentIndex(0)
    tab.edit_freq_list.setText('0.5')
    tab.cmb_elev_mode.setCurrentIndex(0)
    tab.edit_elev_list.setText('0, 45, 90')
    tab.cmb_mesh_workflow.setCurrentIndex(tab.cmb_mesh_workflow.findData('single'))
    tab.cmb_units.setCurrentText('inches')
    tab.cmb_solver_kind.setCurrentIndex(tab.cmb_solver_kind.findData('bor'))
    tab.edit_geo_path.setText(str(geometries/'BOR/pec_cylinder_r4_h10_in.geo'))
    tab.cmb_bor_elev_mode.setCurrentIndex(0)
    tab.edit_bor_elev_list.setText('0')
    export = results/'cylinder.grim'
    tab.edit_output.setText(str(export))
    tab.chk_export_after_solve.setChecked(True)
    run_worker(tab, tab.btn_run, '_solve_thread')
    assert export.is_file(), tab.lbl_status.text()
    assert {line.get_label() for line in tab.canvas.ax.lines} == {'0.5 GHz, VV', '0.5 GHz, HH'}
    with load_grim_npz(str(export)) as data:
        assert data['body_model_amp_vv_real'].size > 0
        assert data['body_model_amp_hh_imag'].size > 0
        assert np.max(data['rcs_power']) > 0
    print('BoR: two curves and verified combined GRIM export.', flush=True)

    tab.cmb_solver_kind.setCurrentIndex(tab.cmb_solver_kind.findData('2d'))
    tab.cmb_units.setCurrentText('meters')
    tab.edit_geo_path.setText(str(geometries/'material_examples/type2_pec.geo'))
    run_worker(tab, tab.btn_currents, '_density_thread')
    assert tab.last_density_result and tab.cmb_result_view.currentData() == 'density_abs', tab.lbl_status.text()
    for key in ('density_abs','density_phase'):
        tab.cmb_result_view.setCurrentIndex(tab.cmb_result_view.findData(key))
        axes = {ax.get_title():ax for ax in tab.canvas.fig.axes if ax.get_title()}
        assert set(axes) == {'VV (TE)', 'HH (TM)'}, axes
        assert all(len(ax.collections) == 2 and len(ax.collections[1].get_array()) for ax in axes.values())
    print('Boundary densities: two channel plots in magnitude and phase, no samples table.',flush=True)
    tab.close()
    app.processEvents()


if __name__ == '__main__':
    main()
