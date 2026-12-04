"""Research overlay: one regrouped Compressed retry inside the certified adaptive controller's per-mesh backend loop.

  python build_overlay_inner.py <export of main 5d39208> <new overlay dir>

Two edits to a disposable copy, nothing else:
  compressed/factor.py   tag the GMRES-cap rejection when it comes from a hierarchical factor during the condition probe,
                         before any right-hand-side batch (Codex's edit, unchanged)
  twod/adaptivity.py     in solve(): after that tagged failure, if this mesh's admitted list was exactly ['compressed'] and
                         the failure's own Dense estimate does not fit, run the same mesh once more with the cluster-ordering
                         axes rotated 30 degrees. One retry per mesh. Every other failure, and a second stall, raise as before.
"""
from pathlib import Path
from shutil import copytree, copy2
import sys
src, dst = map(Path, sys.argv[1:]); root = Path("tools/GHOST/ghost_backend")
copytree(src / "tools/GHOST", dst / "tools/GHOST", ignore=lambda base, names: {"__pycache__"} & set(names))
def edit(relative, pairs):
    f = dst / root / relative; s = f.read_bytes().decode()
    for before, after in pairs:
        before, after = before.replace("\n", "\r\n"), after.replace("\n", "\r\n")
        assert s.count(before) == 1, (relative, before[:60]); s = s.replace(before, after)
    f.write_bytes(s.encode())
edit("compressed/factor.py", [("""                raise HierarchicalRejected('Compressed GMRES did not converge within its cap.')""",
"""                error = HierarchicalRejected('Compressed GMRES did not converge within its cap.')
                from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
                if isinstance(self, HMatrixFactor) and np.isfinite(worst) and self._solve_phase == 'condition_probe' and self.event['rhs_batches'] == 0:
                    error.research_stall = 'hierarchical condition probe'
                raise error""")])
edit("twod/adaptivity.py", [
("""        failures = []
        for index, mode in enumerate(modes):
            selected_options['factorization'] = mode
            indicators = Indicators()
            try:
                # Only the cubic solution can drive the next refinement. The
                # quadratic pass is retained solely for the full-field check.
                with execution_scope(selected_options), _INDICATORS.override(indicators if degree > 2 else None):
                    result = low_level_solver(**kwargs)
                break
            except (MemoryError, BackendNumericalError, np.linalg.LinAlgError) as exc:
                from ghost_backend.twod.assembly.polynomial_pair import discard_backend
                discard_backend(mode)
                if index == len(modes)-1:
""",
"""        failures = []
        from contextlib import nullcontext
        from research_recovery import ordering, announce
        regroup_index = None
        for index, mode in enumerate(modes):
            selected_options['factorization'] = mode
            indicators = Indicators()
            try:
                # Only the cubic solution can drive the next refinement. The
                # quadratic pass is retained solely for the full-field check.
                with (ordering(30) if index == regroup_index else nullcontext()), execution_scope(selected_options), _INDICATORS.override(indicators if degree > 2 else None):
                    result = low_level_solver(**kwargs)
                break
            except (MemoryError, BackendNumericalError, np.linalg.LinAlgError) as exc:
                from ghost_backend.twod.assembly.polynomial_pair import discard_backend
                discard_backend(mode)
                if (regroup_index is None and selection is not None and modes == ['compressed']
                        and getattr(exc, 'research_stall', None)
                        and getattr(exc, 'solver_diagnostics', {}).get('dense_override', {}).get('fits') is False):
                    announce(selection, exc, degree=degree)
                    regroup_index = index + 1
                    modes.append('compressed')
                    failures.append(dict(backend=mode, reason=str(exc)))
                    del exc
                    import gc
                    gc.collect()
                    continue
                if index == len(modes)-1:
""")])
copy2(Path(__file__).with_name("research_recovery_inner.py"), dst / "research_recovery.py")
print("overlay at", dst)
