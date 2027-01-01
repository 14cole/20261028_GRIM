"""Run all orders of the two promising inverse changes beside the existing prefix."""
from argparse import ArgumentParser
from copy import deepcopy
import gc
from pathlib import Path
from unittest.mock import patch

from . import thinner, tree_data, warm_trial


# Each method appears in each position twice. Pair opposite orders.
METHODS = dict(P='prefix', O='order', L='leading')
ORDERS = ('POL','LOP','OLP','PLO','LPO','OPL')
GAIN = .10
REQUIRED = 5


def run(batch,path):
    original = warm_trial.report
    state = tree_data.load(path)
    h,b,w,info = state
    # Assembly is complete. The unused leaf iterator cannot be copied.
    assert h.current is None and h.buffer is None
    h.stream = None
    if len(h)!=18756 or b.shape!=(18756,128):
        raise ValueError('Use the loaded sector 2 at 4 GHz with 128 columns')

    def cloned(chosen):
        assert chosen==path
        # Use a clean copy even for the subsequent independent residual.
        return deepcopy(h),b.copy(),w.copy(),info.copy()

    with patch.object(tree_data,'load',cloned):
        for position,method in enumerate(ORDERS[batch-1]):
            def record(case,start,**values):
                original(case,start,batch=batch,position=position,**values)
            gc.collect()
            with patch.object(warm_trial,'report',record):
                thinner.run(METHODS[method],.03,path,batch)


if __name__=='__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('batch',type=int,choices=range(1,len(ORDERS)+1))
    parser.add_argument('--path',type=Path,default=Path('scratch/tree4.npz'))
    run(**vars(parser.parse_args()))
