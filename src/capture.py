"""Capture only one solve per frequency to scratch. No timed runs use this module."""
import os
from pathlib import Path
from unittest.mock import patch
import numpy as np
from ghost_backend.linalg import sweep
import job
original_worker=job.worker
def worker(payload):
    root=Path(os.environ['CAPTURE'])/str(payload['frequency'])
    root.mkdir(exist_ok=False)
    original=sweep.solve
    saved=[]
    def take(factor,b,*a,**kw):
        before=b.copy()
        v=original(factor,b,*a,**kw)
        path=root/f'{len(saved):05d}.npz'
        np.savez(path,b=before,x=v)
        saved.append((path,v.shape[1]))
        return v
    with patch.object(sweep,'solve',take):
        result=original_worker(payload)
    # If dense HH failed before both channels completed, the final 722 columns are the retry.
    count=0
    for path,n in saved[::-1]:
        if count==722:path.unlink()
        else:count+=n
    assert count==722
    return result

if __name__=='__main__':
    import run,material,capture
    job.worker=capture.worker
    run.setup=material.setup
    run.run()
