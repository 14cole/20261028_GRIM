"""Pack GHOST results after per-setting process peak and CPU checks."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
def pack(f):
    series={};common={}
    for p in [8,12,16]:
        with np.load(HERE/f'smooth_{f}_{p}.npz') as q:
            for key,val in q.items():
                if key in ('az','el','GHz'):
                    if key in common:np.testing.assert_array_equal(common[key],val)
                    common[key]=val
                else:series.setdefault(key,[]).append(val)
    assert np.all(series['converged']) and max(series['residual'])<1e-10
    assert all(np.isfinite(series['cond']))
    np.savez_compressed(HERE/f'ghost_{f}.npz',**series,**common)
if __name__=='__main__':pack(int(sys.argv[1]))
