"""Make a disposable export of just the GHOST backend for a controlled fallback test."""
from pathlib import Path
from shutil import copytree,copy2
import sys
src,dst=map(Path,sys.argv[1:])
root=Path('tools/GHOST/ghost_backend')
copytree(src/root,dst/root,ignore=lambda base,names: {'__pycache__'} & set(names))
paths=['execution/options.py','compressed/factor.py']
for relative in paths:
 f=dst/root/relative
 s=f.read_text()
 if relative=='compressed/factor.py':
    before="""                raise HierarchicalRejected('Compressed GMRES did not converge within its cap.')"""
    after="""                error = HierarchicalRejected('Compressed GMRES did not converge within its cap.')
                from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
                if isinstance(self, HMatrixFactor) and np.isfinite(worst) and self._solve_phase == 'condition_probe' and self.event['rhs_batches'] == 0:
                    error.research_stall = 'hierarchical condition probe'
                raise error"""
    assert s.count(before)==1
    s=s.replace(before,after)
 else:
    before="""            for index,mode in enumerate(modes):
                value=dict(value,factorization=mode)
"""
    after="""            from research_recovery import ordering, announce
            regroup_index = None
            for index,mode in enumerate(modes):
                value=dict(value,factorization=mode)
"""
    assert s.count(before)==1;s=s.replace(before,after)
    before="""                    with execution_scope(value), request_selection_scope(forecast), layer_lu_attempt(selection, mode):"""
    after="""                    with ordering(30 if index == regroup_index else 0), execution_scope(value), request_selection_scope(forecast), layer_lu_attempt(selection, mode):"""
    assert s.count(before)==1;s=s.replace(before,after)
    before="""                    if selection is None or index == len(modes)-1:
                        raise
                    failures.append(dict(backend=mode,error=type(exc).__name__,message=str(exc),"""
    after="""                    if (regroup_index is None and selection is not None and requested_value['factorization']=='automatic'
                            and modes == ['compressed'] and getattr(exc, 'research_stall', None)
                            and getattr(exc, 'solver_diagnostics', {}).get('dense_override', {}).get('fits') is False):
                        announce(selection, exc)
                        regroup_index = index + 1
                        modes.append('compressed')
                    elif selection is None or index == len(modes)-1:
                        raise
                    failures.append(dict(backend=mode,error=type(exc).__name__,message=str(exc),"""
    assert s.count(before)==1;s=s.replace(before,after)
    # Inner calls with explicit modes must inherit rather than reset the active ordering.
    s=s.replace('from research_recovery import ordering, announce','from contextlib import nullcontext\n            from research_recovery import ordering, announce')
    s=s.replace('with ordering(30 if index == regroup_index else 0),','with (ordering(30) if index == regroup_index else nullcontext()),')
 f.write_text(s)
