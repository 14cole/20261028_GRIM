"""Worker diagnostics survive reopening a verified complete frequency sweep."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.execution import frequency_sweep
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.execution.recovery_export import _metadata_file
from ghost_backend.runs.quality import solver_report_text


class TestRecoveryMemoryDeferrals(unittest.TestCase):
    def test_complete_old_and_damaged_run_folders(self):
        def solve(frequencies_ghz, **kwargs):
            f, = frequencies_ghz
            rows = [dict(frequency_ghz=f, theta_inc_deg=0., theta_scat_deg=0., polarization=p,
                         rcs_linear=0., rcs_amp_real=0., rcs_amp_imag=0.) for p in ('VV', 'HH')]
            return dict(samples=rows, co_solved_samples={r['polarization']: [r] for r in rows},
                        polarizations=['VV', 'HH'], polarization_mapping={'VV': 'TE', 'HH': 'TM'}, metadata={})

        details = dict(mode='parallel', units_deferred_for_memory=1,
                       memory_deferrals=[dict(frequency_ghz=1., error='MemoryError', message='tile cap', dense_mesh_rejections=[dict(polynomial_degree=3, coarsening=4., frequency_ghz=1., error_type='MemoryError', reason='previous Dense disk workspace refusal')])])
        with TemporaryDirectory() as directory:
            args = dict(geometry_snapshot={'segments': []}, frequencies_ghz=[1., 2.],
                        elevations_deg=[0.], geometry_units='meters')
            run = RecoveryRun.create(directory, args, {}, 'double', False)
            run.save(2., solve([2.]))
            pool_result = dict(completed=[2.], details=details, unsaved={}, profiles=[], worker_peaks={})
            with patch.object(frequency_sweep, 'compute_parallel', return_value=pool_result):
                live = run_fresh(solve, args, {}, 'double', False, recovery=run)
            execution = live['metadata']['frequency_execution']

            def reopen():
                return RecoveryRun.open(run.directory).result()['metadata']

            self.assertEqual(reopen()['frequency_execution'], execution)
            self.assertIn('1.0 GHz  MemoryError — tile cap', solver_report_text(reopen()))
            self.assertEqual(solver_report_text(reopen()).count('previous Dense disk workspace refusal'),1)
            run.status('interrupted')
            self.assertNotIn('frequency_execution', reopen())
            run.status('exported')
            self.assertEqual(reopen()['frequency_execution'], execution)
            run.store._path(2.).write_bytes(b'damaged checkpoint')
            partial = reopen()
            self.assertTrue(partial['partial_result'])
            self.assertEqual(partial['remaining_frequencies_ghz'], [2.])
            self.assertNotIn('frequency_execution', partial)
            # A complete older folder can lack run-level dispatch metadata.
            run.save(2., solve([2.]))
            run.manifest.pop('frequency_execution')
            run.status('completed')
            self.assertNotIn('frequency_execution', reopen())

    def test_streamed_bor_export_includes_only_affected_sweep_summary(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            part, output = root/'part.npz', root/'metadata.txt'
            np.savez(part, solver_metadata_json=json.dumps({'metadata': {'per_frequency': {'1.0': {}}}}))
            for messages in ([], [dict(frequency_ghz=1., error='MemoryError', message='tile cap', dense_mesh_rejections=[dict(polynomial_degree=3, coarsening=4., frequency_ghz=1., error_type='MemoryError', reason='previous Dense disk workspace refusal')])]):
                execution = dict(mode='parallel', units_deferred_for_memory=len(messages), memory_deferrals=messages)
                result = {'metadata': dict(run_recovery={'completed': 1}, frequency_execution=execution)}
                _metadata_file([part], result, output, bor=True)
                saved = json.loads(output.read_text(encoding='utf-32-le'))['metadata']
                self.assertEqual(saved.get('frequency_execution'), execution if messages else None)
                self.assertEqual(saved['per_frequency'], {'1.0': {}})


if __name__ == '__main__':
    unittest.main()
