"""Evaluate grouped projections without modifying production batch selection."""
from argparse import ArgumentParser
from contextlib import ExitStack
from functools import partial
import sys
from unittest.mock import patch

import numpy as np

from fullwave import solver
from fullwave.axial import assemble_stream
from fullwave.direct import solve_blocks
from fullwave.disk import WaveStore
from fullwave.topology import check
from . import measure
from .defect_trial import active
from .mesh_trace import order
from fullwave.projection import sector


def trial(operator,blocks,b,w,*,threads,mono,cancel,stats,compress_rhs,precision,files,
          hierarchy,wave_batch,looks,observe,constraints,group_log,maximum,panels,merge):
    """The monostatic reciprocal subset of direct.solve_blocks."""
    if not (mono and constraints is None and wave_batch is not None and files and
            hierarchy.get('symmetric') and operator.share==0):
        raise ValueError('Choose symmetric monostatic sweeps on disk, without CHIEF')
    if panels:
        if panels>hierarchy['chunk']:
            raise ValueError('Only reduce the preflight physical wave size')
        hierarchy['chunk'] = panels
    if not maximum:
        return solve_blocks(operator,blocks,b,w,threads=threads,mono=mono,cancel=cancel,stats=stats,
                            compress_rhs=compress_rhs,precision=precision,files=files,hierarchy=hierarchy,
                            wave_batch=wave_batch,looks=looks,observe=observe,constraints=constraints)
    result = np.zeros((looks,2,2),complex)
    with ExitStack() as ctx:
        if not merge:
            ctx.enter_context(patch('fullwave.axial.close_strips',return_value=None))
        matrices = assemble_stream(operator,blocks,threads,cancel,stats,hierarchy,files)
    chunk = hierarchy['chunk']
    spool = matrices[0].cfg.spool
    cache = None
    if len(blocks)>1 and hierarchy.get('cache_waves') is not False:
        wave_batch = cache = WaveStore(spool,wave_batch,stats)
    sequence = sorted(range(len(blocks)),key=lambda i:len(blocks[i].rows))
    peak = max(len(q.rows) for q in blocks)
    for step,idx in enumerate(sequence):
        check(cancel)
        stats.notify('Sector',step+1,len(blocks),stats.piece_bytes,force=True)
        z,matrices[idx] = matrices[idx],None
        guard = z.cfg.budget
        guard.enter('factorization',hierarchy['factor_allocate'])
        factor = z.factor(stats,cancel)
        guard.enter('substitution',hierarchy['solve_allocate'])
        group_log.append(sector(z,factor,blocks[idx],chunk,wave_batch,operator.size,peak,result,threads,
                                cancel,compress_rhs,stats,observe,maximum))
        guard.finish_factor(factor)
        del z,factor
    if cache is not None:
        cache.release()
    stats.scratch_io = spool.report()
    if spool.live or stats.hierarchy.bytes:
        raise ValueError('Sector test did not release every block')
    result *= -1j*operator.k0/(4*np.pi)
    if not np.isfinite(result).all():
        raise ValueError('Nonfinite grouped field')
    return result


def main():
    p = ArgumentParser()
    p.add_argument('maximum',type=int)
    p.add_argument('--panels',type=int)
    p.add_argument('--factor',type=float)
    p.add_argument('--no-merge',action='store_true')
    p.add_argument('--old',action='store_true')
    opts,args = p.parse_known_args()
    if opts.maximum<0 or (opts.panels is not None and opts.panels<=0):
        raise ValueError('Choose a positive number of physical directions and a nonnegative limit')
    if not opts.maximum and opts.no_merge:
        raise ValueError('Use grouped projections for the delayed-merge test')
    log,extra = [],{}
    emit = measure.report
    def report(key,tic,**data):
        emit(key,tic,**data,defect=extra,projection_groups=log,trial=vars(opts))
    runner = partial(trial,group_log=log,maximum=opts.maximum,panels=opts.panels,merge=not opts.no_merge)
    sys.argv[1:] = args
    with ExitStack() as ctx:
        ctx.enter_context(patch.object(solver,'solve_blocks',runner))
        ctx.enter_context(patch.object(measure,'report',report))
        ctx.enter_context(order(not opts.old))
        if opts.factor:
            ctx.enter_context(active(opts.factor,extra))
        measure.main()


if __name__=='__main__':
    main()
