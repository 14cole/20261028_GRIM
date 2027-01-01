"""Replay entire sweeps with an exact row partition or a shorter range search."""
from argparse import ArgumentParser
from contextlib import contextmanager,ExitStack
import sys
from unittest.mock import patch

from fullwave import axial,coordinates
from . import measure,tiling
from .mesh_trace import order

EXPAND = axial.Target.expand
FINISH = axial.Target.finish


@contextmanager
def short_path(log):
    """Only override the postprocessing of a successfully split interval."""
    def expand(t,whole,near,far,cols,coeff,raw):
        strip = coordinates.attempt(t,near,far,cols,coeff,raw,log)
        if strip is None:
            return EXPAND(t,whole,near,far,cols,coeff,raw)
        t.slots[whole].append(strip)
        del t.data,t.projections
        t.ready = whole

    def finish(t,key):
        if hasattr(t,'ready'):
            if key!=t.ready:
                raise ValueError('Mismatched split interaction')
            del t.ready
            return
        FINISH(t,key)

    with patch.object(axial.Target,'expand',expand),patch.object(axial.Target,'finish',finish):
        yield


def main():
    p = ArgumentParser()
    p.add_argument('layout',choices=tiling.METHODS)
    p.add_argument('--old',action='store_true')
    p.add_argument('--short',action='store_true')
    p.add_argument('--late',action='store_true')
    a,rest = p.parse_known_args()
    log = coordinates.statistics()
    emit = measure.report
    def record(key,start,**data):
        emit(key,start,coordinates=log,trial=vars(a),**data)
    with ExitStack() as ctx:
        ctx.enter_context(patch.object(measure,'report',record))
        ctx.enter_context(order(not a.old))
        if a.short:
            ctx.enter_context(short_path(log))
        if a.late:
            ctx.enter_context(patch.object(axial,'close_strips',return_value=None))
        if a.layout!='rows':
            ctx.enter_context(tiling.active(a.layout))
        sys.argv[1:] = rest
        measure.main()


if __name__=='__main__':
    main()
