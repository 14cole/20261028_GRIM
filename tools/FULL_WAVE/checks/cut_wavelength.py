"""Check candidate cut-cell normals at nonzero wavelength on full tensors."""
from argparse import ArgumentParser
from contextlib import ExitStack
from functools import partial
from tempfile import TemporaryDirectory
from time import perf_counter,process_time
from unittest.mock import patch

from fullwave import solve,volume
from . import interface_probe,section_probe
from .grid_waves import JOBS,create,truth,report,compare,pack


METHODS = ('closest','gradient','area')
TRIALS = [(k,n) for n in (18,29) for k in ('warped','graded','radial','uniform')]


def run(index,method):
    kind,n = TRIALS[index]
    ref = truth(kind)
    extra = dict(general=True)
    with TemporaryDirectory() as path, ExitStack() as stack:
        args = create(path,kind)
        args['options'] = dict(volume_cells=n,threads=1)
        if method!='solver':
            if method in section_probe.METHODS:
                stack.enter_context(patch.object(interface_probe,'proposal',section_probe.proposal))
            stack.enter_context(patch.object(volume,'_grid',
                partial(interface_probe.grid,volume._grid,extra,method)))
        start,tick = perf_counter(),process_time()
        out = solve(**args)
        wall,cpu = perf_counter()-start,process_time()-tick
    x = out.field.reshape(-1,4)
    score = compare(x,ref,False)
    score.pop('misses')
    report('cut_wave',start,index=index,method=method,n=n,kind=kind,ka=JOBS[kind][0],
           **extra,wall=wall,cpu_s=cpu,detail=out.diagnostics[0],values=pack(x),score=score)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('index',type=int,choices=range(len(TRIALS)))
    p.add_argument('method',choices=[*METHODS,'solver','all'],nargs='?',default='all')
    args = p.parse_args()
    for method in METHODS if args.method=='all' else (args.method,):
        run(args.index,method)
