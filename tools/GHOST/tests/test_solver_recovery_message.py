"""Desktop failure and cancellation messages follow verified frequency records."""
import tempfile
from threading import Event
import unittest
from unittest.mock import patch

from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.ui.solver import _SolveWorker


class SolverRecoveryMessageTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = directory.name
        self.worker = _SolveWorker(
            {'segments': []}, '', root, [1., 2.], [0.], 'meters', {},
            mesh_certification=False, recovery_root=root, abort_event=Event(),
        )
        self.errors, self.cancellations = [], []
        self.worker.error.connect(self.errors.append)
        self.worker.canceled.connect(self.cancellations.append)

    def save_first_frequency(self):
        # A frequency subprocess reopens the run independently of the GUI worker.
        recovery = RecoveryRun.open(self.worker.recovery.directory)
        rows = [dict(polarization=pol, theta_inc_deg=0., theta_scat_deg=0., frequency_ghz=1.,
                     rcs_linear=0., rcs_amp_real=0., rcs_amp_imag=0.) for pol in ('VV', 'HH')]
        recovery.save(1., dict(samples=rows, polarizations=['VV', 'HH'],
                               polarization_mapping={'VV': 'TE', 'HH': 'TM'},
                               co_solved_samples={row['polarization']: [row] for row in rows}))

    def test_failure_before_first_frequency_keeps_both_failure_details(self):
        message = 'Parallel attempt failed at 1 GHz.\nSerial retry failed: scratch disk is full.'
        with patch('ghost_backend.ui.solver.solve_monostatic_rcs_2d_survey', side_effect=OSError(message)):
            self.worker.run()
        self.assertEqual(self.errors, [message])
        self.assertEqual(self.worker.recovery.manifest['state'], 'failed')
        self.assertEqual(self.worker.recovery.completed(), [])

    def test_cancellation_before_first_frequency(self):
        self.worker.abort_event.set()
        self.worker.run()
        self.assertEqual(self.cancellations, ['Solve canceled; no result was published.'])
        self.assertEqual(self.worker.recovery.manifest['state'], 'interrupted')

    def test_partial_cancellation_after_child_saved_frequency(self):
        def cancel(*_args):
            self.save_first_frequency()
            self.worker.abort_event.set()
            raise InterruptedError('Stopped during second frequency.')

        with patch.object(self.worker, '_run_2d', side_effect=cancel):
            self.worker.run()
        self.assertEqual(self.cancellations, [
            'Stopped during second frequency.\nCompleted frequencies are available in: '
            + str(self.worker.recovery.directory)])
        self.assertEqual(self.worker.recovery.completed(), [1.])

    def test_saved_frequency_overrides_stale_empty_manifest(self):
        message = 'Second frequency failed.'

        def fail(*_args):
            self.worker.recovery.status('failed', message)
            self.save_first_frequency()
            self.assertEqual(self.worker.recovery.manifest['completed_frequencies_ghz'], [])
            raise RuntimeError(message)

        with patch.object(self.worker, '_run_2d', side_effect=fail):
            self.worker.run()
        self.assertEqual(self.errors, [
            message + '\nCompleted frequencies are available in: ' + str(self.worker.recovery.directory)])

    def test_damaged_checkpoint_overrides_stale_completion_list(self):
        message = 'Second frequency failed.'

        def fail(*_args):
            self.save_first_frequency()
            run = self.worker.recovery
            run.status('failed', message)
            self.assertEqual(run.manifest['completed_frequencies_ghz'], [1.])
            checkpoint, = (run.directory / 'frequencies').glob('*.npz')
            checkpoint.write_bytes(b'truncated')
            raise RuntimeError(message)

        with patch.object(self.worker, '_run_2d', side_effect=fail):
            self.worker.run()
        self.assertEqual(self.errors, [message])


if __name__ == '__main__':
    unittest.main()
