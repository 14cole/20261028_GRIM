"""Audit physical-sector reactions and reconstruct the product profile."""
from argparse import ArgumentParser
from collections import defaultdict
from math import isclose
from statistics import mean

import numpy as np

from .krylov_report import ROOT, field, read
from .metrics import score


SEARCH = 'ordinary balance slice shallow wide gauss update square half guard ordinary'.split()


def read_runs(search):
    (base,) = read(ROOT/'product_profile.jsonl')
    (tree,) = read(ROOT/'tree_build4.jsonl')
    for key in ('ghz', 'unknowns', 'sector', 'n', 'columns', 'kind', 'threads_input'):
        assert base[key] == tree[key]
    assert base['initial_bytes'] == tree['tree_bytes']
    ref = field(base).ravel()
    assert base['variant'] == 'profile' and ref.shape == (base['columns'],)
    more = read(ROOT/'product_search.jsonl') if search else []
    if more:
        assert [(r['trial'], r['variant']) for r in more] == list(enumerate(SEARCH))
    rows = [base] + more
    for r in rows:
        for key in ('ghz', 'unknowns', 'sector', 'n', 'columns', 'kind', 'threads_input',
                    'initial_bytes', 'max_rank', 'factor_bytes', 'cpu', 'numpy', 'scipy'):
            assert r[key] == base[key]
        assert r['threads'] == 1
        assert isclose(r['wall'], r['setup'] + r['solve'])
        assert isclose(r['cpu_s'], r['setup_cpu_s'] + r['solve_cpu_s'])
        z = field(r).ravel()
        assert z.shape == ref.shape
        for key, val in score(z, ref).items():
            assert isclose(val, r['score'][key], abs_tol=1.e-13), (key, val, r['score'])
        assert r['full_residual'] >= 0 and r['solution_change'] >= 0
    return rows


def profile(r):
    table = ['## Attribution', '',
             'Each entry counts logical complex matrix products before tiling. '
             'Count eight real operations per term, ignoring the output sign '
             'and the initial destination. Sum process CPU and elapsed time '
             'inside each wrapper, including validation and work between BLAS calls. '
             'LU, reflector applications, triangular solves, NumPy and SciPy operations '
             'outside these wrappers are excluded. Throughput uses CPU time.', '',
             '| Stage | Operation | Calls | Gflop | Wall s | CPU s | Gflop/s |',
             '|:---|:---|---:|---:|---:|---:|---:|']
    groups = defaultdict(list)
    for op in r['products']:
        assert op['flops'] == 8*op['m']*op['n']*op['k']*op['calls']
        groups[op['phase'], op['tag']].append(op)
    def row(label, items):
        count = sum(a['calls'] for a in items)
        work = sum(a['flops'] for a in items)*1.e-9
        wall = sum(a['wall'] for a in items)
        cpu = sum(a['cpu_s'] for a in items)
        return (f'| {label} | {count} | {work:.2f} | {wall:.3f} | {cpu:.3f} | '
                f'{work/cpu:.2f} |')
    for (phase, tag), ops in sorted(groups.items()):
        table.append(row(f'{phase} | {tag}', ops))
    table.append(row('Both | All', r['products']))
    total = sum(op['cpu_s'] for op in r['products'])
    assert 0 < total < r['cpu_s']
    table += ['', f'These products account for {100*total/r["cpu_s"]:.1f}% of the '
              'instrumented factorization and substitution CPU time. In the '
              'symmetric join, symmetric means the nominally reciprocal matrix '
              'Uᵀ A⁻¹ U, schur denotes a negative product of two different '
              'interface matrices and response denotes the action on a child '
              'solution. Subtractions update a view or remove a factored correction.',
              '', '### Largest logical workloads', '',
              'Give the output rows, output columns and number of terms per entry. '
              'Sort by total work for each stage, operation, calling class and '
              'shape. The JSON record includes the smaller calls.', '',
              '| Stage | Operation | m × n × k | Calls | Gflop | Wall s | CPU s | Gflop/s |',
              '|:---|:---|---:|---:|---:|---:|---:|---:|']
    for op in sorted(r['products'], key=lambda e: -e['flops'])[:12]:
        label = '{phase} | {tag} | {m} × {n} × {k}'.format(**op)
        table.append(row(label, [op]))
    return table


def check(rows):
    table = ['## Cost and numerical changes', '',
             'One factorization and one block substitution. Time excludes loading, '
             'writing and checking. Give peak resident memory up to substitution '
             'and for the whole process including the double-precision audit. '
             'After solving, reload the unfactored blocks and form every residual '
             'in double precision. Give the largest relative column residual and '
             'largest relative solution change from the instrumented run. '
             'Report maximum absolute magnitude changes of the complex reaction '
             'above and below −40 dB relative to the peak of the instrumented '
             'run. These partial contributions to the far field omit the other '
             'sectors. The residual is against a compressed matrix and cannot '
             'test physical accuracy.', '',
             '| Experiment | Factor s | Solve s | CPU s | Peak MiB | With audit MiB | Residual | Δx | Band dB | Weak dB |',
             '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        table.append('| {variant} | {setup:.3f} | {solve:.3f} | {cpu_s:.3f} | '
                     '{factor_peak_MiB:.1f} | {peak_MiB:.1f} | {full_residual:.5g} | '
                     '{solution_change:.5g} | {score[worst_dB]:.5g} | '
                     '{score[weak_worst_dB]:.5g} |'.format(**r))
    return table


def trials(rows):
    table = ['## Candidate changes', '',
             'The ordinary path divides large products across the output '
             'and normally leaves the reduction intact. Balance keeps the '
             'reduction together where possible and favors square output tiles. '
             'Slice, shallow and wide choose tile areas for reduction lengths '
             'of 1,024, 384 and 4,096, then fit a balanced number of reductions '
             'to the work limit of 320 million complex terms per call. Gauss '
             'computes the complex product with three real products plus '
             'conversions. Update changes only subtractions. Square combines '
             'slice with update.', '',
             'Half also reflects the upper triangle of nominally symmetric products '
             'at the joins. Since the two factors contain rounding errors, the '
             'lower triangle can differ. Guard checks six sign probes with a '
             'relative Frobenius tolerance of 1e−5 and repeats the full product '
             'on failure. No test is made for small products. Use the mean '
             'CPU time of the two ordinary trials as the denominator for changes. '
             'Temporal noise can exceed a small effect.', '',
             '| Candidate | Products changed | Updates changed | Reflected | Retried | Probe defect | Factor CPU s | Solve CPU s | CPU change |',
             '|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    ordinary = [r['cpu_s'] for r in rows if r['variant']=='ordinary']
    assert len(ordinary) == 2
    ref = mean(ordinary)
    for r in rows:
        c = r.get('change')
        if not c:
            assert r['variant'] == 'ordinary'
            continue
        probe = f"{c['max_defect']:.4g}" if r['variant']=='guard' else '–'
        table.append(f"| {r['variant']} | {c['products']} | {c['updates']} | "
                     f"{c['mirrored']} | {c['rejected']} | {probe} | "
                     f"{r['setup_cpu_s']:.3f} | {r['solve_cpu_s']:.3f} | "
                     f"{100*(r['cpu_s']/ref-1):+.2f}% |")
    table += ['', f'The two ordinary process times differed by '
              f'{100*abs(ordinary[0]-ordinary[1])/ref:.2f}% of their mean. '
              'A promising result here requires checking a complete sweep '
              'before changing a solver default.']
    return table


def write(search):
    rows = read_runs(search)
    r = rows[0]
    text = ['# Multiplication in a physical surface factor', '',
            f'Linux x64, {r["cpu"]}, four-core quota. Use one BLAS thread '
            f'(NumPy {r["numpy"]}, SciPy {r["scipy"]}) in a low-priority '
            'process sharing the host with a sweep. CPU time is more useful '
            'here than elapsed time for comparing arithmetic costs.', '',
            'Use the [4 GHz loaded tree](TREES.md) of the 100 inch finned '
            f'body. This matrix has {r["n"]:,} unknowns in symmetry sector '
            f'{r["sector"]} of a {r["unknowns"]:,}-current problem. Factor '
            'in complex single precision and solve the same '
            f'{r["columns"]} right-hand sides using the same retained ranks. '
            f'The largest rank is {r["max_rank"]:,}. The stored blocks take '
            f'{r["initial_bytes"]/2**20:.2f} MiB. Their factors use '
            f'{r["factor_bytes"]/2**20:.2f} MiB.', '']
    text += profile(r) + [''] + check(rows)
    if search:
        text += [''] + trials(rows[1:])
    text += ['', '## Repeat from tools/FULL_WAVE', '',
             'The measurements reused the tree from `9b59faa`. When building '
             'from scratch, generate the input once with the following command '
             'from that revision. Keep it for all comparisons. The report '
             'alone uses the JSON records in this directory.', '', '~~~bash',
             'mkdir -p scratch',
             'OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 '
             'python -m checks.tree_data scratch/tree4.npz --ghz 4 --kind loaded '
             '--leaf 1280 --sector 2 --count 128',
             '~~~', '', 'In the current checkout run', '', '~~~bash',
             'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
             'nice -n 19 python -m checks.product_profile profile >results/product_profile.jsonl']
    if search:
        text += ['j=0', 'for method in ' + ' '.join(SEARCH) + '; do',
                 '  nice -n 19 python -m checks.product_profile "$method" --trial "$j" || exit',
                 '  j=$((j+1))', 'done >results/product_search.jsonl']
    text += ['python -m checks.product_report' + (' --search' if search else ''), '~~~']
    (ROOT/'PRODUCT_TILES.md').write_text('\n'.join(text)+'\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--search', action='store_true')
    write(**vars(parser.parse_args()))
