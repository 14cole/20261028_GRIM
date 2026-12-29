def solve_then_exit(payload):
    """Test process only. End the worker immediately before sending its receipt."""
    import os
    from ghost_backend.execution.frequency_sweep import _compute
    value=_compute(payload)
    if payload['frequency']==1.0:
        os._exit(23)
    return value
