"""Measure the cost of each physical strip before constructing the factor tree."""
from argparse import ArgumentParser
from contextlib import ExitStack
from pathlib import Path
import sys
from time import perf_counter, process_time
from unittest.mock import patch

import numpy as np

from fullwave import axial, hierarchy, lowrank
from . import measure
from .mesh_trace import order


def main():
    # Leave --save to checks.measure, even when --save-panels is absent.
    p = ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--old', action='store_true')
    p.add_argument('--save-panels', type=Path)
    p.add_argument('--compressor', default='current')
    a, rest = p.parse_known_args()
    if a.save_panels is not None:
        a.save_panels.mkdir(parents=True, exist_ok=True)
    rows, active = [], []
    emit = measure.report
    current = hierarchy.approximate
    ordinary = axial.reduce_piece
    compact = axial.compact_piece
    if a.compressor != 'current':
        from .strip_basis import method
        variant = method(a.compressor)

    def approximate(data, tol, limit, cancel, **kwargs):
        if not active:
            return current(data, tol, limit, cancel, **kwargs)
        rec = active[-1]
        rec.update(limit=limit, tolerance=tol)
        if a.save_panels is not None:
            name = a.save_panels / f'panel{len(rows):04}.npy'
            np.save(name, data)
        t, c = perf_counter(), process_time()
        result = None
        if a.compressor != 'current':
            result = variant(data, tol, limit, cancel, rec)
        if result is None:
            result = current(data, tol, limit, cancel, **kwargs)
        rec.update(wall_s=perf_counter()-t, cpu_s=process_time()-c,
                   rank=0 if result is None else len(result[1]),
                   bound=0. if result is None else float(result[2]))
        return result

    def one(tag, data, physical, invoke, args):
        record = dict(stage=tag, rows=len(data), cols=data.shape[1], lifted=physical,
                      bytes=data.nbytes, rank=-1, bound=0., wall_s=0., cpu_s=0.)
        active.append(record)
        try:
            out = invoke(*args)
        finally:
            active.pop()
        record['stored'] = 0 if out is None else out.bytes
        rows.append(record)
        return out

    def direct(data, cfg):
        return one('exact', data, len(data), ordinary, (data, cfg))

    def folded(q, data, cfg, info):
        return one('folded', data, len(q), compact, (q, data, cfg, info))

    def log(*args, **kwargs):
        emit(*args, compressor=a.compressor, old=a.old, panels=rows,
             archive=str(a.save_panels) if a.save_panels is not None else None, **kwargs)

    sys.argv[1:] = rest
    with ExitStack() as ctx:
        ctx.enter_context(order(not a.old))
        ctx.enter_context(patch.object(measure, 'report', log))
        ctx.enter_context(patch.object(hierarchy, 'approximate', approximate))
        ctx.enter_context(patch.object(axial, 'reduce_piece', direct))
        ctx.enter_context(patch.object(axial, 'compact_piece', folded))
        measure.main()


if __name__ == '__main__':
    main()
