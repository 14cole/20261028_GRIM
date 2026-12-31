"""Try in-place residual updates inside symmetric inverse applications."""
from argparse import ArgumentParser
from pathlib import Path
from contextlib import nullcontext
from unittest.mock import patch

import numpy as np

from fullwave import lowrank,blocked
from fullwave.topology import check
from . import response


def direct_updates(self,b,cancel=None,*,overwrite=False):
    check(cancel)
    x = b if overwrite else np.array(b,dtype=self.y1.dtype,order='F',copy=True)
    u,v = x[:self.left.n],x[self.left.n:]
    # Form both reduced right sides, then use BLAS beta=1 and update
    # those arrays in place. Only two rank times width arrays survive.
    q = blocked.product(lowrank._resident(self.y1).T,u,cancel)
    p = blocked.product(lowrank._resident(self.y2).T,v,cancel)
    blocked.subtract_view(self.f,q,p,cancel)
    self.inner.solve(p,cancel,overwrite=True)
    blocked.subtract_view(self.g,p,q,cancel)
    self.left.solve(u,cancel,overwrite=True)
    self.right.solve(v,cancel,overwrite=True)
    blocked.subtract_product(lowrank._resident(self.y1),p,u,cancel)
    blocked.subtract_product(lowrank._resident(self.y2),q,v,cancel)
    return x


def run(path,label,mode):
    early = mode in ('reuse','both')
    low = mode in ('tall','both')
    with patch.object(lowrank.SymmetricJoin,'solve',direct_updates) if early else nullcontext():
        response.run(path,label,'tall' if low else 'full',2.e-6,900,64,'current')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('path',type=Path)
    p.add_argument('label')
    p.add_argument('mode',choices=['control','reuse','tall','both'])
    run(**vars(p.parse_args()))
