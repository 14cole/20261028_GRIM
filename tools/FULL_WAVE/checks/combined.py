"""Stack the isolated CPU variants and include setup, solution and field checks."""
from argparse import ArgumentParser
from contextlib import ExitStack, contextmanager
from pathlib import Path
from time import perf_counter, process_time
from unittest.mock import patch

import numpy as np

from fullwave import assembly, axial, coordinates, solve
from . import orbit, pair_kernel, pick, twins
from .baseline import fixture
from .coated_suite import model
from .coordinate_trial import short_path
from .large_pec import load
from .mesh_trace import order
from .paired_sweep import POLICIES, activate
from .metrics import report, score

VARIANTS = ['plain', 'maps', 'orbits', 'twins', 'cluster', 'combined', 'short'] + POLICIES


@contextmanager
def active(kind, variant, kernel, lib, batch, tile):
    """Use isolated experimental libraries. Only the free-space operator is changed."""
    stats = dict(variant=variant, kernel=kernel, tile=tile,
                 test_calls=0, source_calls=0, rectangles=0, shortcut=0)
    log = coordinates.statistics()
    init = assembly.Operator.__init__
    selectors = {}
    def prepare(op, *args, **kw):
        init(op, *args, **kw)
        if batch is not None:
            op.native = batch
        if variant != 'plain':
            selectors[op] = pick.select(op, 'colkeep')

    def selection(op, idx, source):
        stats['source_calls' if source else 'test_calls'] += 1
        return selectors[op]('source' if source else 'test', idx)

    def direct(it, targets, cols, a, b):
        stats['rectangles'] += 1
        return orbit.direct(it, targets, cols, a, b, lib, tile)

    with ExitStack() as stack:
        if variant != 'plain' or batch is not None:
            stack.enter_context(patch.object(assembly.Operator, '__init__', prepare))
        if variant != 'plain':
            stack.enter_context(patch.object(assembly.Operator, '_select', selection))
        records = []
        if variant in POLICIES:
            stats['parity'] = stack.enter_context(activate(variant))
        if variant in ('orbits', 'twins', 'cluster', 'combined', 'short') or variant in POLICIES:
            if kind == 'skin' and variant != 'orbits':
                records = stack.enter_context(twins.active(lib, variant=='cluster', tile))
            else:
                stack.enter_context(patch.object(axial, '_reduce_exact', direct))
        if variant == 'short':
            stack.enter_context(short_path(log))
        yield stats
        stats['coordinates'] = log
        if records:
            stats.update(rectangles=len(records), shortcut=sum(r['kept']<r['total'] for r in records),
                         original=sum(r['width']*r['total'] for r in records),
                         integrated=sum(r['extended']*r['kept'] for r in records))


def cfg(kind, quality, ghz):
    if kind == 'skin':
        if ghz != 4. or quality != 'survey':
            raise ValueError('The retained same-mesh impedance control is for survey at 4 GHz')
        options = dict(quality=quality, algorithm='symmetric', threads=4, leaf_size=2048,
                       rank_tolerance=3e-5, scratch_dir='scratch', pack_scratch=True,
                       factor_tolerance=.03, defer_merges=True, cache_waves=True,
                       correction_cache_gb=.6, projection_looks=181)
        return options, load('disk-4','inverse_fields.csv')
    if quality == 'survey':
        options = dict(quality='survey', algorithm='axial', threads=4)
        return options, load(f'coarse-{ghz:g}', 'current_fields.csv')
    return dict(threads=4), load(f'default-{ghz:g}', 'current_fields.csv')


def run(kind, variant, ghz, quality, kernel, tile):
    if kind != 'skin' and variant in ['twins','cluster']+POLICIES:
        raise ValueError('Only the impedance case has paired currents')
    if kernel is None:
        kernel = ('joint' if kind=='skin' else 'divide') if variant in ['combined','short']+POLICIES else 'original'
    label = f'{kind}-{ghz:g}-{quality}-{variant}-{kernel}-{tile}'
    cfgs, truth = cfg(kind, quality, ghz)
    inputs = {} if kind=='pec' else model('loaded')
    surface, az, el, _ = fixture('rocket', ghz)
    batch = None
    if kernel != 'original':
        batch = pair_kernel.build()
        batch.fw_experiment(pair_kernel.NAMES.index(kernel))
    lib = orbit.build() if variant not in ('plain','maps') else None
    start, cpu = perf_counter(), process_time()
    with order(kind=='pec'), active(kind, variant, kernel, lib, batch, tile) as counts:
        out = solve(surface, [ghz], az, [0.], options=cfgs, **inputs)
    wall, ticks = perf_counter()-start, process_time()-cpu
    field = out.field[:,0,0,:]
    assert np.all(el==0) and field.shape == truth.shape
    path = Path('scratch')/f'combined-{label}.npy'
    path.parent.mkdir(exist_ok=True)
    np.save(path, field)
    stats = score(field[:,:2], truth[:,:2])
    report('combined', start, label=label, ghz=ghz, kind=kind, quality=quality, options=cfgs,
           changes=counts, wall_s=wall, cpu_s=ticks, save=str(path), details=out.diagnostics[0],
           cross_m=float(abs(field[:,2:]).max()), **stats)


if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('kind',choices=['pec','skin'])
    p.add_argument('variant',choices=VARIANTS)
    p.add_argument('--ghz',type=float,default=4.)
    p.add_argument('--quality',choices=['standard','survey'],default='survey')
    p.add_argument('--kernel',choices=pair_kernel.NAMES)
    p.add_argument('--tile',type=int,default=0)
    run(**vars(p.parse_args()))
