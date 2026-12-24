"""True error of GHOST's certified results on bodies with corners, beside the error the certificate reports.

    python studies/corner_grading/certified.py --rules today plus1:0.2 --results new.jsonl

``automatic`` is the application's default (quadratic candidate, cubic check); ``linear`` is a pair of
linear meshes; ``exponent`` is ``automatic`` with its own weak stretching toward corners replaced by
GHOST's exponent rule, which the fixed meshes use. The reference is a cubic mesh of twelve panels per wavelength graded very deeply.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import inspect
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

import numpy as np

import corners
from ghost_backend.twod import geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified

# Sized so that the automatic mode does use its higher-order elements (512 linear panels or more).
CASES = (('strip', 8.), ('knife', 4.), ('wedge', 3.), ('square', 3.), ('ell', 3.), ('duct', 2.), ('octagon', 3.), ('lossy square', 3.),
         ('jump', 3.), ('corner jump', 3.), ('glass square', 1.), ('dense square', 1.), ('glass wedge', 1.), ('coated square', 1.),
         ('shell', 1.), ('patch', 1.5), ('dense patch', 1.5))


def exponent_graded():
    """GHOST's mesh builder with two expressions changed: the automatic mode's elements are graded by the
    exponent rule of the fixed meshes instead of being stretched toward every junction and corner."""
    source = inspect.getsource(geometry._build_panels)
    for old, new in (('protected_vertices(geometry_snapshot, meters_scale) if hp and grading else set()', 'set()'),
                     ('_SharpVertices() if hp or not grading else', '_SharpVertices() if not grading else'),
                     ('prim_len, prim_len / max(1, count), plan', "prim_len, prim_len / max(1, count / (geometry_snapshot['_2d_hp_coarsening'] if hp else 1)), plan")):
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    names = {}
    exec('from __future__ import annotations\n'+source, geometry.__dict__, names)
    return corners.nested(*[patch.object(module, '_build_panels', names['_build_panels'])
                            for module in list(sys.modules.values()) if getattr(module, '_build_panels', None) is geometry._build_panels])


def certified(shape, frequency, strategy, rule):
    snapshot, directory, units = corners.load(shape)
    options = dict(mesh_strategy='global' if strategy == 'linear' else 'adaptive', factorization='dense', assembly_threads=corners.THREADS,
                   blas_threads=corners.THREADS, rhs_compression='off')
    started = time.perf_counter()
    with corners.execution_scope(options, limit_blas=True), corners.installed(rule, 3), (exponent_graded() if strategy == 'exponent' else corners.nested()):
        result = solve_monostatic_rcs_2d_certified(snapshot, [frequency], corners.ANGLES.tolist(), geometry_units=units,
                                                   material_base_dir=directory)
    meta, gate = result['metadata'], result['metadata']['mesh_convergence']
    fields = np.array([complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in result['samples']]).reshape(len(corners.ANGLES), 2)
    adaptive = meta.get('adaptive_mesh', {})
    return fields, dict(n=meta.get('dense_largest_system'), s=round(time.perf_counter()-started, 2), certified=meta['mesh_convergence_certified'],
                        higher_order=bool(adaptive.get('used')), steps=len(adaptive.get('steps', [])),
                        reason=adaptive.get('reason'), condition=meta.get('condition_est_max'),
                        reported={k: v for k, v in gate.items() if isinstance(v, (int, float, bool))})


def study(job):
    shape, frequency, strategies, rules = job
    reference = corners.solve(shape, frequency, 3, 12, 'deep')[0]
    records = []
    for strategy in strategies:
        for rule in rules:
            record = dict(shape=shape, f=frequency, strategy=strategy, rule=rule)
            try:
                fields, report = certified(shape, frequency, strategy, rule)
                record.update(report, **corners.score(fields, reference))
            except Exception as error:
                record['failed'] = '{}: {}'.format(type(error).__name__, str(error)[:300])
            records.append(record)
    return records


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--shapes', nargs='+'); p.add_argument('--strategies', nargs='+', default=['automatic', 'exponent'])
    p.add_argument('--rules', nargs='+', default=['today', 'plus1:0.2']); p.add_argument('--processes', type=int, default=4)
    p.add_argument('--bodies', nargs='+', default=[], metavar='body:NAME,GHZ'); p.add_argument('--results', type=Path)
    a = p.parse_args()
    cases = [c for c in CASES if not a.shapes or c[0] in a.shapes]+[(s, float(f)) for s, f in (b.rsplit(',', 1) for b in a.bodies)]
    jobs = [(s, f, a.strategies, a.rules) for s, f in cases]
    with ProcessPoolExecutor(a.processes) as pool:
        for part in pool.map(study, jobs):
            for r in part:
                if a.results:
                    with a.results.open('a') as out:
                        out.write(json.dumps(r)+'\n')
                if 'failed' in r:
                    print('{shape} {f:g} GHz {strategy} {rule}: {failed}'.format(**r), flush=True); continue
                print('{shape:<13} {f:g} GHz {strategy:<9} {rule:<10} {n:>5} {s:>5.1f} s  certified {certified}  higher order {higher_order}  '
                      'true dB40 {0:.4f} {1:.4f}  err {2:.1e} {3:.1e}'.format(*r['dB40'], *r['err'], **r), flush=True)


if __name__ == '__main__':
    main()
