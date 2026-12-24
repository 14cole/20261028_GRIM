"""Second solve of a coated metal body that only the condition limit refused."""
from ghost_backend.execution.errors import ConditionLimitError
from ghost_backend.execution.options import _COATING_POTENTIAL, coating_potential
from ghost_backend.execution.runtime import ScopedValue

# A list while a solve can be repeated; the regional formulation adds to it
# when the layout admits the core potential.
_ADMITTED = ScopedValue('ghost_core_potential_admitted', default=None)
MESSAGE = 'Condition limit exceeded. Solving the coated body again with the core potential.'
NOTE = ('The usual coating potential exceeded the condition limit. '
        'The core potential, which has no false resonance in a lossy coating, gave this result.')


def admit(layout):
    """Record that the refused system can be solved with the core potential."""
    admitted = _ADMITTED.get()
    if admitted is not None and 'core_potential_available' in layout:
        admitted.append(True)


def solve_with_retry(solve, progress=None):
    """Return ``solve()``; repeat it with the core potential after a condition refusal.

    Results of the standard potential are never replaced: the second solve
    runs only where the first one returns nothing. It keeps every limit. An
    explicit ``GHOST_2D_COATING_POTENTIAL`` is honored without a retry.
    """
    if _ADMITTED.get() is not None or coating_potential() != 'standard':
        return solve()
    admitted = []
    with _ADMITTED.override(admitted):
        try:
            return solve()
        except ConditionLimitError as exc:
            if not admitted:
                raise
            # Its traceback holds the refused matrix and factors.
            refused = exc.with_traceback(None)
            refused.__cause__ = refused.__context__ = None
    if progress is not None:
        progress(0, 1, MESSAGE)
    try:
        with _COATING_POTENTIAL.override('core'):
            result = solve()
    except ValueError as exc:
        refused.args = (f'{refused} The core potential gave no result either: {exc}',)
        raise refused from exc
    result['metadata'].update(core_coating_used=True, core_coating_retry=str(refused))
    return result
