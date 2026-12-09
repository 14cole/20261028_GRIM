"""Exercise list/range capture, native Qt solve, recovery metadata, plots and export."""
import json
import base64
from shutil import copyfile
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox


def choose(combo, key):
    i = combo.findData(key)
    assert i >= 0,key
    combo.setCurrentIndex(i)


def main():
    from ghost_backend.ui.solver import SolverTab
    from ghost_backend.io.grim import load_grim_npz,compute_dbke_from_linear
    from ghost_backend.execution.recovery import RecoveryRun
    root, out = [Path(s).resolve() for s in sys.argv[1:3]]
    out.mkdir(exist_ok=True,parents=True)
    fixture = out/'type2_pec.geo'
    copyfile(root/'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type2_pec.geo',fixture)
    app = QApplication.instance() or QApplication([])
    tab = SolverTab()
    tab.resize(1250,850)
    tab.show()
    assert tab.cmb_obs_mode.isHidden()
    tab.edit_geo_path.setText(str(fixture))
    choose(tab.cmb_scatter_mode,'bistatic')
    choose(tab.cmb_mesh_workflow,'single')
    tab.cmb_units.setCurrentText('meters')
    tab.cmb_freq_mode.setCurrentText('List')
    tab.edit_freq_list.setText('.9, 1.2')
    tab.cmb_elev_mode.setCurrentText('List')
    tab.edit_elev_list.setText('0 37')
    assert tab.cmb_obs_mode.currentText() == 'List'
    assert tab._capture_run_setup()['observation_angles_deg'] == [0,30,60,90,120,150,180]
    preset = [4.5,-28,153]
    tab.edit_obs_angles.setText('4.5 -28 153')
    assert tab._capture_run_setup()['observation_angles_deg'] == preset
    tab.cmb_obs_mode.setCurrentText('Range')
    assert tab._capture_run_setup()['observation_angles_deg'] == list(range(181))
    tab.edit_obs_start.setText('15')
    tab.edit_obs_stop.setText('-15')
    tab.edit_obs_step.setText('0')
    try:
        tab._capture_run_setup()
    except ValueError:
        pass
    else:
        raise AssertionError('Zero step accepted')
    expected=list(range(15,-16,-5))
    tab.edit_obs_step.setText('-5')
    assert tab._capture_run_setup()['observation_angles_deg'] == expected
    choose(tab.cmb_scatter_mode,'monostatic')
    assert tab.cmb_obs_mode.isHidden() and not tab._capture_run_setup()['observation_angles_deg']
    choose(tab.cmb_scatter_mode,'bistatic')
    tab.cmb_obs_mode.setCurrentText('List')
    assert tab._capture_run_setup()['observation_angles_deg'] == preset
    tab.edit_obs_angles.setText(' '.join(map(str,expected)))
    tab.chk_export_after_solve.setChecked(True)
    results={}
    for mode in ('Range','List'):
        tab.cmb_obs_mode.setCurrentText(mode)
        assert tab._capture_run_setup()['observation_angles_deg'] == expected
        tab.edit_output.setText(str(out / (mode+'.grim')))
        loop = QEventLoop()
        timer = QTimer(singleShot=True)
        timer.timeout.connect(loop.quit)
        with patch.object(QMessageBox,'critical') as fatal, patch.object(QMessageBox,'warning') as warn:
            tab.btn_run.click()
            assert tab._solve_thread, (fatal.call_args,warn.call_args,tab.lbl_status.text())
            tab._solve_thread.finished.connect(loop.quit)
            timer.start(120000)
            loop.exec()
            assert timer.isActive(), tab.lbl_status.text()
            fatal.assert_not_called()
            timer.stop()
        assert tab.last_result is not None
        assert len(tab.canvas.ax.lines)==8
        run=RecoveryRun.open(Path(tab.last_result['_recovery_run']))
        assert run.request()['arguments']['observation_angles_deg']==expected
        assert len(run.completed())==2
        files = sorted(out.glob(mode+'*.grim'))
        assert len(files)==2,files
        output=[]
        metadata=[]
        lines={line.get_label():line for line in tab.canvas.ax.lines}
        for f in files:
            inc = {'0':0,'37':37}[f.stem.split('_')[-1]]
            with load_grim_npz(str(f)) as g:
                raw=str(g['solver_metadata_json'])
                md=json.loads(raw)
                assert md['scattering_mode']=='bistatic'
                assert md['metadata']['quality_gate']['passed']
                assert md['metadata']['frequency_execution']['computed_frequencies']==2
                assert len(md['sample_diagnostics']) > 0
                manifest_json=str(g['recovery_inputs_json'])
                recovery_inputs=json.loads(manifest_json)
                recovered_request=json.loads(base64.b64decode(recovery_inputs['files_base64']['request.json']))
                assert recovered_request['arguments']['observation_angles_deg']==expected
                metadata.append((raw, manifest_json))
                assert list(g['azimuths'])==sorted(expected)
                assert list(g['frequencies'])==[.9,1.2]
                real_imag=g['rcs_amp_real']+1j*g['rcs_amp_imag']
                assert real_imag.shape==(len(expected),1,2,2) and np.isfinite(real_imag).all()
                output.append(real_imag.copy())
                for fi,freq in enumerate(g['frequencies']):
                    for pi,pol in enumerate(g['polarizations']):
                        line=lines.pop(f'{freq:g} GHz, {pol}, incidence {inc:g}deg')
                        np.testing.assert_array_equal(line.get_xdata(),g['azimuths'])
                        wanted=[compute_dbke_from_linear(x,freq) for x in g['rcs_power'][:,0,fi,pi]]
                        np.testing.assert_allclose(line.get_ydata(),wanted,atol=2e-5,rtol=0)
        assert not lines
        assert metadata[0]==metadata[1],'The per-incidence files must carry the same full solver metadata.'
        results[mode]=np.stack(output)
    assert np.max(np.abs(results['Range'])) > 0
    np.testing.assert_allclose(results['Range'],results['List'],rtol=1e-12,atol=1e-13)
    delta=np.max(np.abs(results['Range']-results['List']))
    stats={'observations_as_requested':expected,'matching_gui_curves':8,
           'files_per_run':2,'maximum_complex_difference':float(delta)}
    (out/'gui-summary.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
    print(stats,flush=True)
    tab.close()
    app.processEvents()


if __name__=='__main__':
    main()
