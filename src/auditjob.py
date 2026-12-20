"""Instrument the actual pool worker, outside timing. Keep one file per solve call."""
from pathlib import Path
from unittest.mock import patch
import os
import numpy as np

def capture(payload):
    from ghost_backend.execution.frequency_sweep import _compute
    from ghost_backend.linalg import sweep
    old = sweep.solve
    prefix = Path(os.environ['CAPTURE']) / str(payload['frequency'])
    prefix.mkdir(exist_ok=True)
    i = 0
    def traced(factor, b, *a, **kw):
        nonlocal i
        before = b.copy()
        x = old(factor, b, *a, **kw)
        np.savez(prefix/f'{i:03}.npz', b=before, x=x)
        i += 1
        return x
    with patch.object(sweep,'solve',traced):
        return _compute(payload)
