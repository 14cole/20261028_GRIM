"""Compare tiny, medium and long inner dimensions with both worker counts."""
from argparse import ArgumentParser
from statistics import median

from .product_probe import SHAPES, METHODS, DEPTH, plan
from .krylov_report import ROOT, read


def load(group):
    rows = read(ROOT/f'product_probe{group}.jsonl')
    assert [row['shape'] for row in rows] == list(SHAPES)
    for row in rows:
        assert row['threads'] == group and row['cpu'] == rows[0]['cpu']
        assert row['case'] == 'product_probe'
        name = row['shape']
        kind, m, n, k = SHAPES[name]
        assert tuple(row[key] for key in ('kind','m','n','k')) == SHAPES[name]
        assert len(row['rows']) == 4*len(METHODS)
        for trial in range(1, 5):
            batch = [e for e in row['rows'] if e['repeat'] == trial]
            assert sorted(e['variant'] for e in batch) == sorted(METHODS)
            for cell in batch:
                assert cell['wall'] > 0 and cell['cpu_s'] > 0 and cell['max_error'] >= 0
                assert abs(cell['gflops']*cell['wall']-8.e-9*m*n*k) < 1.e-10
                if cell['variant'] != 'ordinary':
                    dims = plan(m, n, k, DEPTH[cell['variant']])
                    assert dims == tuple(cell['dimensions'])
    return rows


def summary(rows):
    group = rows[0]['threads']
    out = [f'## BLAS threads per process, {group}', '',
           '| Case | Method | Tile m × n × k | Wall s | CPU s | Gflop/s | Time ratio | Max error | Peak MiB |',
           '|:---|:---|---:|---:|---:|---:|---:|---:|---:|']
    ratios = {key:[] for key in METHODS}
    for r in rows:
        groups = {key:[item for item in r['rows'] if item['variant'] == key] for key in METHODS}
        def at(key, name):
            return median(c[name] for c in groups[key])
        baseline = at('ordinary', 'wall')
        for key in METHODS:
            rec = groups[key]
            tile = '–' if key=='ordinary' else ' × '.join(map(str, rec[0]['dimensions']))
            wall, cpu = at(key,'wall'), at(key,'cpu_s')
            ratio = wall/baseline
            ratios[key].append(ratio)
            worst = max(c['max_error'] for c in rec)
            rate = 8.e-9*r['m']*r['n']*r['k']/wall
            out.append(f"| {r['shape']} | {key} | {tile} | {wall:.4f} | {cpu:.4f} | "
                       f"{rate:.2f} | {ratio:.4f} | {worst:.5g} | {r['peak_MiB']:.1f} |")
    out += ['', 'Across shapes, the median ratios of elapsed times were ' +
            ', '.join(f'{key} {median(ratios[key]):.4f}' for key in METHODS[1:]) + '.']
    return out


def write(four):
    groups = [1, 4] if four else [1]
    data = [load(group) for group in groups]
    first = data[0][0]
    assert all(r['cpu']==first['cpu'] and r['scipy']==first['scipy'] for rows in data for r in rows)
    text = ['# Matrix products with long reductions', '',
            f"Linux x64, {first['cpu']}, four-core quota, SciPy {first['scipy']}. "
            'The single-thread trials ran at low priority alongside other calculations. '
            'Run the four-thread trials separately. Within one process per case, '
            'use the same complex64 arrays and interleave four trials of each '
            'partition in two orders and their reversals. The [physical-sector test]'
            '(PRODUCT_TILES.md) describes the partitions and checks their effect '
            'on the solved fields.', '',
            'Report the median elapsed time, median process CPU time and '
            'throughput from median elapsed time at eight operations per '
            'complex multiply-add. Time ratio is relative to the ordinary '
            'routine on the same operands. Lower is faster. Time the operation '
            'including the output allocation for products. For both subtraction '
            'methods prepare the new destination before starting the clock. '
            'Resident memory is the peak for the entire process, shared by all '
            'methods and checks.', '',
            'Draw real and imaginary entries from a standard normal distribution. '
            'Test the action on eight sign vectors by double-precision multiplication '
            'from the right, Y = A(BΩ) or Y = CΩ − A(BΩ). Compare every '
            'column with the action of the computed product in double precision. '
            'Report the largest relative Euclidean error over vectors and repeats. '
            'Verify that surrounding rows remain unchanged on subtractions. '
            'These are synthetic products. They test arithmetic and speed only.', '',
            'The first two shapes occur in the factorization. Long and wave model '
            'a domain of the size in the [impedance run](LARGE_SKIN.md) at an '
            'assumed rank. Back removes a correction from a block of this size. '
            'Panel subtracts a triangular update using an offset leading dimension.', '',
            '| Case | Operation | m | n | k |', '|:---|:---|---:|---:|---:|']
    for name, (kind, m, n, k) in SHAPES.items():
        text.append(f'| {name} | {kind} | {m:,} | {n:,} | {k:,} |')
    for rows in data:
        text += [''] + summary(rows)
    text += ['', '## Repeat from tools/FULL_WAVE', '', '~~~bash']
    for workers in groups:
        cmd = 'nice -n 19 ' if workers==1 else ''
        text += [f'export OPENBLAS_NUM_THREADS={workers} OMP_NUM_THREADS={workers} MKL_NUM_THREADS={workers}',
                 'for s in ' + ' '.join(SHAPES) + '; do',
                 f'  {cmd}python -m checks.product_probe "$s" --repeat 4 || exit',
                 f'done >results/product_probe{workers}.jsonl']
    text += ['python -m checks.product_probe_report' + (' --four' if four else ''), '~~~']
    (ROOT/'PRODUCT_SHAPES.md').write_text('\n'.join(text)+'\n', encoding='utf-8')


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('--four', action='store_true')
    write(**vars(parser.parse_args()))
