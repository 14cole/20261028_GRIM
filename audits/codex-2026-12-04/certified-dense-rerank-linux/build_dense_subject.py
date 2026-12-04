"""Create an isolated test copy from main commit 5d39208."""
from pathlib import Path
from shutil import copytree,copy2
import sys
root, dest = map(Path,sys.argv[1:])
pkg=Path('tools/GHOST/ghost_backend')
copytree(root/pkg, dest/pkg, ignore=lambda _, names: {'__pycache__'} & set(names))
copy2(Path(__file__).with_name('research_dense_retry.py'),dest/pkg/'execution/research_dense_retry.py')
def replace(content,old,new):
    if content.count(old)!=1: raise ValueError('Wrong matching source fragment: '+old)
    return content.replace(old,new)
p=dest/pkg/'compressed/factor.py'
s=p.read_text()
s=replace(s,"                raise HierarchicalRejected('Compressed GMRES did not converge within its cap.')","""                failure = HierarchicalRejected('Compressed GMRES did not converge within its cap.')
                from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
                if (isinstance(self, HMatrixFactor) and self._solve_phase == 'condition_probe'
                    and self.event['rhs_batches'] == 0 and np.isfinite(worst)):
                    failure.research_dense_stall = True
                raise failure""")
p.write_text(s)
p=dest/pkg/'twod/adaptivity.py'
s=p.read_text()
s=replace(s,'        failures = []\n        for index, mode in enumerate(modes):','''        from contextlib import nullcontext
        from ghost_backend.execution.research_dense_retry import eligible as can_reprice, plan_remaining
        from ghost_backend.execution.selection import request_selection_scope
        failures = []
        retry_forecast = None
        for index, mode in enumerate(modes):
            stalled = None''')
s=replace(s,"                with execution_scope(selected_options), _INDICATORS.override(indicators if degree > 2 else None):","""                with (request_selection_scope(retry_forecast) if retry_forecast is not None else nullcontext()), execution_scope(selected_options), _INDICATORS.override(indicators if degree > 2 else None):""")
s=replace(s,"                if index == len(modes)-1:\n                    steps.append","""                if index == len(modes)-1 and can_reprice(exc, modes, selection, kwargs):
                    # End the exception handler before repricing in the same live ledger.
                    # Only the original type, scalar diagnostics and description are needed downstream.
                    stalled = exc.with_traceback(None)
                    stalled.__context__ = stalled.__cause__ = None
                elif index == len(modes)-1:
                    steps.append""")
s=replace(s,"            gc.collect()\n        metadata = result['metadata']","""            gc.collect()
            if stalled is not None:
                try:
                    plan = plan_remaining(kwargs, selected_options)
                except MemoryError:
                    plan = None
                if plan is None:
                    steps.append(dict(polynomial_degree=degree, coarsening=snapshot['_2d_hp_coarsening'],
                        backend=mode, seconds=time.perf_counter()-before, status='failed',
                        error_type=type(stalled).__name__, reason=str(stalled)))
                    raise stalled
                retry_forecast, details = plan
                modes.append('dense')
                selected_options['angle_batch_size'] = min(selected_options['angle_batch_size'], details['angle_batch_size'])
                failures[-1]['remaining_dense_admission'] = details
                if progress_callback is not None:
                    progress_callback(0, 1, f"Dense retry on mesh P{degree}: {details['unknowns']} unknowns, "
                        f"forecast {details['dense_peak_gib']:.4f} GiB under {details['budget_gib']:.4f} GiB")
        metadata = result['metadata']""")
p.write_text(s)
