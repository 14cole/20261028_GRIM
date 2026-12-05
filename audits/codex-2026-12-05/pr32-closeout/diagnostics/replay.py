"""Replay the published 100 GHz failure record through unchanged GUI and recovery code."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from collections import Counter
import json
import sys

from PySide6.QtWidgets import QApplication, QMessageBox
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.runs.quality import solver_report_text
from ghost_backend.ui.solver import SolverTab, _SolveWorker

record = json.loads(Path(sys.argv[1]).read_text())
reasons = record['dense_mesh_rejections']
assert reasons == record['diagnostics']['dense_mesh_rejections']
exc = MemoryError(record['message'])
exc.dense_mesh_rejections = reasons
exc.solver_diagnostics = record['diagnostics']
app = QApplication.instance() or QApplication([])
tab = SolverTab()
worker = _SolveWorker({}, '', '', [100.], [0.], 'meters', {})
worker.error.connect(tab._on_solver_error)
with TemporaryDirectory() as directory:
    args = dict(geometry_snapshot={'segments': []}, frequencies_ghz=[98.,100.], elevations_deg=[0.], geometry_units='meters')
    run = RecoveryRun.create(directory, args, {}, 'double', False)
    run.status('failed', exc)
    worker.recovery = run
    with patch.object(worker, '_run_2d', side_effect=exc), patch.object(QMessageBox,'critical') as popup:
        worker._execute_profiled_run()
        app.processEvents()
        popup.assert_called_once()
        dialog = popup.call_args.args[-1]
        assert tab.lbl_status.text() == 'Solve failed: '+dialog
        assert dialog.startswith(str(exc))
        assert all('Dense P'+str(r['polynomial_degree']) in dialog and r['reason'] in dialog for r in reasons)
    manifest = RecoveryRun.open(run.directory).manifest
    assert manifest['message'] == str(exc)
    assert manifest['dense_mesh_rejections'] == reasons
    try:
        RecoveryRun.open(run.directory).result()
    except ValueError as err:
        empty=str(err)
    rows = [dict(frequency_ghz=98., theta_inc_deg=0., theta_scat_deg=0., polarization=p,
                 rcs_linear=0., rcs_amp_real=0., rcs_amp_imag=0.) for p in ('VV', 'HH')]
    run.save(98.,dict(metadata={}, samples=rows,co_solved_samples={r['polarization']:[r] for r in rows},
                      polarizations=['VV','HH'], polarization_mapping={'VV':'TE','HH':'TM'}))
    run.status('failed',exc)
    partial=RecoveryRun.open(run.directory).result()['metadata']
    report=solver_report_text(partial)
    assert partial['remaining_frequencies_ghz'] == [100.]
    assert all(r['reason'] not in report for r in reasons)
    result=dict(source='Claude physical c_fail_p32.json at 9e2fd3b; GUI and recovery replay on 56940a9 using the archived scalar data',terminal_chars=len(str(exc)),dialog_chars=len(dialog),dense_rows=len(reasons),
                distinct_dense_rows=len({json.dumps(r,sort_keys=True) for r in reasons}),terminal_primary=str(exc).split(' Earlier adaptive')[0],
                each_reason_count_in_dialog={reason:dialog.count(reason) for reason in {r['reason'] for r in reasons}},
                reason_first_appearance_precedes_tagged_reasons=any(r['reason'] in str(exc) for r in reasons),
                empty_reopen_message=empty,manifest_equal=True,partially_recovered_remaining_frequencies=partial['remaining_frequencies_ghz'],
                partial_report_includes_failed_frequency_history=any(r['reason'] in report for r in reasons))
    Path('result.json').write_text(json.dumps(result,indent=2))
    Path('dialog.txt').write_text(dialog)
    print(json.dumps(result,indent=2))
tab.close()
