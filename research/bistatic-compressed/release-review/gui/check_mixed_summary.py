"""Read the live and exported backend labels from actual one and two-frequency GUI runs."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

def run(root, output):
    sys.path[:0] = [str(root/'tools/GHOST'), str(root)]
    import numpy as np
    from PySide6.QtCore import QEventLoop,QTimer
    from PySide6.QtWidgets import QApplication,QMessageBox
    from ghost_backend.ui.solver import SolverTab
    from ghost_backend.runs.quality import solver_report_text
    from ghost_backend.execution.recovery import RecoveryRun
    app=QApplication.instance() or QApplication([])
    tab=SolverTab()
    tab.show()
    path=output/'dielectric.geo'
    shutil.copyfile(root/'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type3_bulk_dielectric.geo',path)
    def choose(control,value):
        loc=control.findData(value)
        assert loc>=0,(control,value)
        control.setCurrentIndex(loc)
    tab.edit_geo_path.setText(str(path))
    tab.cmb_units.setCurrentText('meters')
    choose(tab.cmb_scatter_mode,'bistatic')
    choose(tab.cmb_mesh_workflow,'single')
    b=tab.bistatic_options_widget
    choose(b.factorization,'compressed')
    choose(b.order,2)
    choose(b.density_mode,'panels_per_wavelength')
    b.panels_per_wavelength.setValue(17)
    b.grading.setChecked(False)
    tab.cmb_freq_mode.setCurrentIndex(0)
    tab.cmb_elev_mode.setCurrentIndex(0)
    tab.edit_elev_list.setText('15, -70')
    tab.edit_obs_angles.setText('113,-173,37,2,51')
    def reduce(m):
        k=['linear_backend','solver_method','solver_method_requested','cpu_factorization_requested','polynomial_degree','mesh_convergence_certified','dense_largest_system']
        d={x:m.get(x) for x in k}
        d['factors']=[{a:f.get(a) for a in ('operator','backend','storage','interaction_lists','system_dofs','formulation') if a in f} for f in m.get('compressed_factors',[])]
        if m.get('compressed_factors'):
            d['factor_evidence_keys']=list(m['compressed_factors'][0].keys())
        d['exec_opt']=(m.get('execution_options') or {}).get('factorization')
        if m.get('channel_metadata'):
            d['channels']={p:reduce(v) for p,v in m['channel_metadata'].items()}
        if m.get('frequency_metadata'):
            d['frequencies']={str(e['frequency_ghz']):reduce(e['metadata']) for e in m['frequency_metadata']}
        return d
    summary={}
    for n,freqs in ((2,'.8,7.0'),):
        tab.edit_freq_list.setText(freqs)
        prefix='bist'+str(n)
        tab.edit_output.setText(str(output/(prefix+'.grim')))
        tab.chk_export_after_solve.setChecked(True)
        wait=QEventLoop()
        timer=QTimer(singleShot=True)
        timer.timeout.connect(wait.quit)
        with patch.object(QMessageBox,'warning'),patch.object(QMessageBox,'critical') as err,patch.object(QMessageBox,'information'):
            tab.btn_run.click()
            assert tab._solve_thread,err.call_args
            tab._solve_thread.finished.connect(wait.quit)
            timer.start(210000)
            wait.exec()
            assert timer.isActive(),tab.lbl_status.text()
            timer.stop()
            assert not err.called,err.call_args
        result=tab.last_result
        meta=result['metadata']
        report=solver_report_text(meta)
        entry={'live':reduce(meta),'reportlines':[s for s in report.splitlines() if 'backend' in s.lower() or 'Uncertified' in s],'ui_label':tab.lbl_result_details.text(),'execution':meta['frequency_execution'].get('mode'),'exports':{}}
        raw=result['_recovery_run']
        directory=raw.directory if isinstance(raw,RecoveryRun) else Path(raw)
        recovered=RecoveryRun.open(directory)
        entry['reopened']=reduce(recovered.result()['metadata'])
        for file in sorted(output.glob(prefix+'*.grim')):
            with np.load(file,allow_pickle=False) as parsed:
                values=json.loads(str(parsed['solver_metadata_json']))
                entry['exports'][file.name]={'header':str(parsed['history']),'grid':list(parsed['rcs_complex'].shape),'metadata':reduce(values['metadata'])}
        checks = [entry['live'], entry['reopened']] + [v['metadata'] for v in entry['exports'].values()]
        assert len(entry['exports']) == 2
        for m in checks:
            assert m['linear_backend'] == 'mixed' and m['solver_method'] == 'compressed_cpu',m
            assert m['cpu_factorization_requested'] == 'compressed'
            for channel in m['channels'].values():
                assert channel['linear_backend'] == 'mixed'
            for f,expected in [('0.8','cpu_compressed'),('7.0','cpu_hmatrix')]:
                record = m['frequencies'][f]
                assert record['linear_backend'] == expected,(f,record)
                assert all(c['linear_backend'] == expected for c in record['channels'].values())
        assert 'Linear backend: mixed' in entry['reportlines'],entry['reportlines']
        for file,record in entry['exports'].items():
            assert 'Uncertified P2' in record['header'] and record['grid'] == [5,1,n,2]
        summary[prefix]=entry
        (output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
        print(prefix,'backend',entry['live']['linear_backend'],'method',entry['live']['solver_method'],'frequencies',list(entry['live'].get('frequencies',{})),'labels',entry['reportlines'],list(entry['exports']),flush=True)
    tab.close()
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    a.output.mkdir(exist_ok=True,parents=True)
    run(a.root.resolve(),a.output.resolve())
