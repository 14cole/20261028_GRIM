"""Measure a complete FEM-BI solve after element-separator elimination."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter, process_time

import numpy as np

from . import edge_fem as fem
from .fem_cases import sphere
from .fronts import Fronts
from .metrics import report
from .rocket_report import read
from .tensor_cases import compare, directions
from .tensor_reference import PROFILES, R, material


def run(row, leaf, order):
    args = {k:row[k] for k in ['name','mapping','ka','mono','rescale','level','threads']}
    threads = args.pop('threads')
    name, kind, ka = args['name'], args['mapping'], args['ka']
    label = Path(row['path']).stem + f'-{order}-{leaf}'
    az, el, tx = directions(row['mono'])
    profile = PROFILES[name]
    eps, mu = material(profile.eps,kind), material(profile.mu,kind)
    stats = {}
    def condense(dom, a):
        block = Fronts(dom, a, leaf, order)
        stats.update(block.summary())
        return block
    start, cpu = perf_counter(), process_time()
    dom = sphere(row['level'], row['rescale'])
    mesh = perf_counter() - start
    values, d = fem.run(dom, ka/R, eps, mu, np.repeat(az, len(el)), np.tile(el, len(az)),
                        tx, threads=threads, condense=condense)
    duration, ticks = perf_counter() - start, process_time() - cpu
    errors, difference, saved = {}, {}, {}
    with np.load(row['path'], allow_pickle=False) as raw:
        np.testing.assert_array_equal(raw['az'],az)
        np.testing.assert_array_equal(raw['el'],el)
        saved.update(az=az, el=el, reference=raw['reference'])
        for method, x in values.items():
            y = raw[method]
            saved[method] = x
            saved[method+'_original'] = y
            difference[method] = float(abs(x-y).max())
            np.testing.assert_allclose(x, y, atol=5e-10, rtol=1e-8)
            score = compare(x, saved['reference'], row['mono'])
            score.pop('misses',None)
            errors[method] = score
    path = 'scratch/front-'+label+'.npz'
    np.savez_compressed(path, **saved)
    report('fronts', start, label=label, path=path, baseline=row['path'], order=order, leaf=leaf,
           details=d, mesh_s=mesh, wall_s=duration, cpu_s=ticks, errors=errors,
           difference_m=difference, fronts=stats, **args)


if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('name')
    p.add_argument('--file',type=Path,default=Path('results/fem.jsonl'))
    p.add_argument('--order',choices=['span','small'],default='small')
    p.add_argument('--leaf',type=int,default=120)
    p.add_argument('--level',type=int,default=3)
    p.add_argument('--mono',action='store_true')
    p.add_argument('--rescale',action='store_true')
    a = p.parse_args()
    original, = [r for r in read(a.file) if r['name']==a.name and r['level']==a.level and
                 r['mono']==a.mono and r['rescale']==a.rescale]
    run(original, a.leaf, a.order)
