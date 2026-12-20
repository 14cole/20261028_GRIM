"""Capture only the worker attempt which returned both channels, outside timing."""
from pathlib import Path
from unittest.mock import patch
from functools import wraps
import os
import numpy as np

def capture(payload):
    from ghost_backend.execution.frequency_sweep import _compute
    from ghost_backend.linalg import sweep
    from ghost_backend.twod import solver
    original = solver.solve_monostatic_rcs_2d_single_polarization
    old = sweep.solve
    prefix = Path(os.environ['CAPTURE']) / str(payload['frequency'])
    prefix.mkdir(exist_ok=True)
    counts=[]
    i=0
    @wraps(original)
    def channel(*args,**kwargs):
        nonlocal i
        if kwargs['polarization']=='TE':
            counts.append(0)
            i=0
            (prefix/str(len(counts))).mkdir()
        return original(*args,**kwargs)
    def traced(factor,b,*args,**kwargs):
        nonlocal i
        before=b.copy()
        x=old(factor,b,*args,**kwargs)
        folder=prefix/str(len(counts))
        np.savez(folder/f'{i:03}.npz',b=before,x=x)
        counts[-1]+=x.shape[1]
        i+=1
        return x
    with patch.object(sweep,'solve',traced), patch.object(solver,'solve_monostatic_rcs_2d_single_polarization',channel):
        result=_compute(payload)
    assert counts and counts[-1]==722,counts
    if len(counts)>1:print('worker retry',payload['frequency'],counts,flush=True)
    (prefix/'complete').write_text(str(len(counts)))
    return result
