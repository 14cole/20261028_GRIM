"""Observe the message carried into the real desktop's solver error dialog without a modal wait."""
from types import SimpleNamespace
from unittest.mock import patch
from PySide6.QtWidgets import QApplication, QMessageBox
from ghost_backend.ui.solver import _SolveWorker, SolverTab

app = QApplication.instance() or QApplication([])
worker = _SolveWorker({}, '', '', [3.], [0.], 'meters', {})
error = MemoryError('Reference mesh is too large')
error.dense_mesh_rejections = [dict(polynomial_degree=3, coarsening=8., frequency_ghz=3.,
                                    error_type='MemoryError', reason='Original Dense workspace reason')]
with patch.object(worker, '_run_2d', side_effect=error), patch.object(QMessageBox, 'critical') as popup:
    tab = SolverTab()
    worker.error.connect(tab._on_solver_error)
    worker._execute_profiled_run()
    app.processEvents()
    popup.assert_called_once()
    print(popup.call_args.args[-1])
    assert 'Original Dense workspace reason' in tab.lbl_status.text()
    assert 'Original Dense workspace reason' in popup.call_args.args[-1]
    tab.close()
