def fail_one(payload):
    from ghost_backend.execution.frequency_sweep import _compute
    if payload['frequency'] == 1.15:
        raise MemoryError('TEST: injected exhausted Compressed worker grant')
    return _compute(payload)
