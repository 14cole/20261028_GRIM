"""Record the checks relaxed for a diagnostic run."""
from ghost_backend.execution.runtime import ScopedValue

_RELAXED = ScopedValue('ghost_diagnostic_relaxed_checks', default=None)


def active():
    return bool(_RELAXED.get())
