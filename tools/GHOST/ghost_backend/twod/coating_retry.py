"""Second solve of a body with bounded regions that only the condition limit refused."""
from ghost_backend.execution.errors import ConditionLimitError
from ghost_backend.execution.options import _COATING_POTENTIAL, coating_potential
from ghost_backend.execution.runtime import ScopedValue

# A list while a solve can be repeated; the regional formulation adds the
# potential to it that the layout admits for the second solve.
_ADMITTED = ScopedValue('ghost_second_potential_admitted', default=None)
MESSAGES = {
    'core': 'Condition limit exceeded. Solving the coated body again with the core potential.',
    'reversed': 'Condition limit exceeded. Solving again with the reversed potential in the bounded regions.'}
NOTES = {
    'core': 'The usual coating potential exceeded the condition limit. '
            'The core potential, which has no false resonance in a lossy coating, gave this result.',
    'reversed': 'The usual potential of the bounded regions exceeded the condition limit. '
                'The reversed potential, which has no false resonance in them, gave this result.'}
RECORDS = {'core': 'core_coating_retry', 'reversed': 'reversed_potential_retry'}


def admit(layout):
    """Record the potential with which the refused system can be solved again."""
    admitted = _ADMITTED.get()
    if admitted is not None and 'second_potential' in layout:
        admitted.append(layout['second_potential'])


def takes_over(error):
    """Whether the reversed potential solves the body now, instead of the usual one on finer meshes.

    Their condition number is usually higher still, and each of them costs
    more than the whole second solve.
    """
    return isinstance(error, ConditionLimitError) and (_ADMITTED.get() or [None])[-1] == 'reversed'


def report_lines(metadata):
    """What the run report says about second solves."""
    return [NOTES[mode] for mode, record in RECORDS.items() if metadata.get(record)]


def solve_with_retry(solve, progress=None):
    """Return ``solve()``; repeat it with the admitted potential after a condition refusal.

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
    mode = admitted[-1]
    if progress is not None:
        progress(0, 1, MESSAGES[mode])
    try:
        with _COATING_POTENTIAL.override(mode):
            result = solve()
    except ValueError as exc:
        refused.args = (f'{refused} The {mode} potential gave no result either: {exc}',)
        raise refused from exc
    result['metadata'].update({'core_coating_used' if mode == 'core' else 'reversed_potential_used': True,
                               RECORDS[mode]: str(refused)})
    return result
