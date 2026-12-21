"""Generate an isolated research patch relative to the 97ecbdcd correction overlay."""
from pathlib import Path
import sys,difflib
def amend(file,edits):
    p=Path(sys.argv[1])/'ghost_backend'/file
    src=p.read_bytes()
    nl='\r\n' if b'\r\n' in src else '\n'
    s=src.decode().replace('\r\n','\n')
    for a,b in edits:
        assert s.count(a)==1,a
        s=s.replace(a,b)
    out=s.replace('\n',nl).encode()
    other=p.with_suffix('.candidate')
    with other.open('xb') as f:f.write(out)
    other.replace(p)
    dest=('tools/GHOST/ghost_backend/'+file).encode()
    return b''.join(difflib.diff_bytes(difflib.unified_diff,src.splitlines(True),out.splitlines(True),b'a/'+dest,b'b/'+dest))
sweep=amend('linalg/sweep.py',[
("""    result = state.x @ recovery + new_solution @ extension
    evidence['solved_columns'] += rank""","""    evidence['solved_columns'] += rank
    if existing and state.operator_version != _operator_version(factor):
        # Never multiply a saved span from an older fit by new coefficients.
        state.bind(factor)
        evidence['retained_basis_columns'] = 0
        evidence['fallback_batches'] += 1
        evidence['fallback_columns'] += count
        evidence['generation_discards'] = evidence.get('generation_discards', 0) + 1
        if auto:
            _auto_outcome(evidence, hint, False)
        del new_solution, q, extension, recovery
        return _direct(factor, rhs, evidence, count)
    result = state.x @ recovery + new_solution @ extension""")])
fields=amend('twod/fields.py',[
("""        for start in range(0, len(angles), batch_size):""","""        # A sampled-row rejection may tighten H in place during a later solve.
        # Retain one fit for this polarization, including adaptive indicators.
        from ghost_backend.twod.adaptivity import _INDICATORS
        generation = getattr(matrix, 'assembly_generation', None)
        indicators = _INDICATORS.get() if generation is not None else None
        scores = indicators.scores.copy() if indicators is not None else None
        start = progress = 0
        replayed = False
        while start < len(angles):"""),
("""                relative = factor.relative_residual
            # Even""","""                relative = factor.relative_residual
                if generation is not None and matrix.assembly_generation != generation:
                    if replayed or matrix.assembly_generation != generation + 1:
                        raise RuntimeError('Unstable compressed operator during angular sweep.')
                    generation = matrix.assembly_generation
                    factor.event['final_generation'] = generation
                    if start:
                        if receive_cut is not None:
                            raise RuntimeError('Operator changed after streaming began. Discard this cut.')
                        replayed = True
                        factor.event['generation_replayed_columns'] = stop
                        if scores is not None:
                            indicators.scores.clear()
                            indicators.scores.update(scores)
                        if loads is not None:
                            loads.pop('latest', None)
                        if sweep_basis is not None:
                            sweep_basis = SweepBasis(batch_size)
                        solution = relative = rhs = None
                        start = 0
                        continue
            # Even"""),
("""                state.checkpoint(stop, len(angles))

            solution = density = rhs = None""","""                progress = max(progress, stop)
                state.checkpoint(progress, len(angles))

            start = stop
            solution = density = rhs = None""")])
Path(sys.argv[2]).write_bytes(sweep+fields)
