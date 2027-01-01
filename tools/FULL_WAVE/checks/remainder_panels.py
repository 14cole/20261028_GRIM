"""Interleave the previous and current library on ordinary physical rows."""
from argparse import ArgumentParser
from copy import copy
import ctypes as ct
import hashlib
from pathlib import Path
from time import perf_counter, process_time

import numpy as np

from fullwave.direct import row_plan
from .axial_cost import setup
from .metrics import report


PREVIOUS = '6d6246c577efca7b1b4039d1c0597b3b899d65a5e8ea60a4482814d5a15a3ae5'


COMBINED = '8e77c34009a90128a9eb180cc96d2eee256ba8b56838baf66b7133e820f8295d'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(kind,ghz,width,previous,combined):
    start = perf_counter()
    problem = setup(ghz,kind,'survey',1280,1.e-5,1,None)
    operator = problem.operator
    take = row_plan(problem.blocks)[0]
    rows = take[np.linspace(0,len(take)-1,min(width,len(take))).round().astype(int)]
    if digest(previous)!=PREVIOUS:
        raise ValueError('Use the previous Linux library from the specified revision')
    def using(path):
        other = copy(operator)
        other.native = ct.CDLL(str(path.resolve()))
        other._panels = None
        for name in ('fw_assemble','fw_panels'):
            method = getattr(other.native,name)
            sample = getattr(operator.native,name)
            method.argtypes,method.restype = sample.argtypes,sample.restype
        return other
    before = using(previous)
    if combined:
        path = Path('scratch/remainder/lib/wave.so')
        if digest(path)!=COMBINED:
            raise ValueError('Run checks.remainder_build --combined first')
        operator = using(path)
    current = digest(operator.native._name)
    assert current!=PREVIOUS
    def integrate(a):
        now,tick = perf_counter(),process_time()
        z = a.submatrix(rows,threads=1)
        return z,dict(wall=perf_counter()-now,cpu_s=process_time()-tick)

    control,_ = integrate(before)
    integrate(operator)
    samples = []
    for trial in range(4):
        order = [('previous',before),('current',operator)]
        for name,item in order[::(-1 if trial%2 else 1)]:
            result,t = integrate(item)
            diff = result-control
            samples.append(dict(variant=name,trial=trial,
                                relative=float(np.linalg.norm(diff)/np.linalg.norm(control)),
                                maximum=float(abs(diff).max()),**t))
            del diff,result
    report('ordinary_panels',start,kind=kind,ghz=ghz,dof=operator.size,rows=len(rows),
           previous=PREVIOUS,current=current,samples=samples)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=['pec','loaded'])
    p.add_argument('--ghz',type=float,default=3.)
    p.add_argument('--width',type=int,default=128)
    p.add_argument('--previous',type=Path,default=Path('scratch/wave-prior.so'))
    p.add_argument('--combined',action='store_true')
    run(**vars(p.parse_args()))
