"""Compare sparse input selection in the actual one- and four-worker layout."""
from collections import defaultdict
from pathlib import Path
from statistics import median

from .rocket_report import read

ROOT = Path('results')


def write():
    rows = read(ROOT/'row_windows.jsonl')
    grouped = defaultdict(list)
    cpu, = {r['cpu'] for r in rows}
    assert all(r['system']=='linux' and r['threads']==4 and r['error']==0. for r in rows)
    for r in rows:
        grouped[r['kind'],r['ghz'],r['leaf'],r['width']].append(r)
    assert len(grouped)==6
    lines = ['# Sparse row windows for large systems','',
        f'Linux x64, {cpu}, four-core quota shared with development tests. A fresh process per rectangle. '
        'Prepare the same folded mesh and current selections as [the map tests](SELECTION.md). '
        'Use one serial loop or a four-worker pool per slab. Four workers use disjoint '
        'sets of test rows and share a source map. These are setup operations. '
        'The timing excludes physical integration, including the field solver. '
        'Every active face, row start, index and coefficient must agree with the '
        'original map. The [kernel test](../checks/test_row_windows.py) checks '
        'complex matrix values separately.','',
        'Current selects columns from a global CSR matrix. Colkeep extracts from CSC and '
        'retains the latest source selection across slabs. Slice does the same and '
        'sets up only the row starts visited by the native kernel. Fixed also gathers '
        'the half currents by direct indexing if every current has the same number '
        'of half edges. The latter two still reserve an array for the global starts. '
        'Only test maps use these windows. They cannot be passed to a general CSR routine.','',
        'Median milliseconds over three random orders. Each trial builds one lookup and '
        'takes three passes over the same enabled faces. Build is reported separately. '
        'Wall covers all passes. CPU includes the build. Report the maximum process '
        'RSS over the repeats and the wall ratio to current for the same workers.','',
        '| Model | GHz | Columns | Rows | Workers | Method | Build ms | Wall ms | CPU ms | Ratio | MiB | Map error |',
        '|:---|---:|---:|---:|---:|:---|---:|---:|---:|---:|---:|---:|']
    commands = []
    for (kind,ghz,leaf,width),group in grouped.items():
        assert len(group)==24
        trial = group[0]
        h = trial['case_info']
        assert all(r['entries']==trial['entries'] and r['case_info']==h and
                   r['workers']==4 and r['rounds']==3 for r in group)
        commands.append(f'  python -m checks.row_windows {kind} {ghz:g} --leaf {leaf} --width {width} || exit')
        for n in (1,4):
            for method in ('current','colkeep','slice','fixed'):
                values = [r for r in group if r['mode']==method and r['active']==n]
                assert sorted(r['cycle'] for r in values)==[0,1,2]
                setup,wall,ticks = [1000*median(r[key] for r in values)
                                    for key in ('setup_s','wall_s','cpu_s')]
                if method=='current':
                    base = wall
                peak = max(r['peak_MiB'] for r in values)
                lines.append(f"| {kind} | {ghz:g} | {h['columns']:,} | {h['rows']} | {n} | {method} | "
                             f"{setup:.3f} | {wall:.3f} | {ticks:.3f} | {base/wall:.3f}× | {peak:.1f} | 0 |")
    lines += ['','## Reproduce','',
        'Use the last command to rescore the [raw timings](row_windows.jsonl).','',
        '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        '(',*commands,') >results/row_windows.jsonl','python -m checks.window_report','~~~','']
    (ROOT/'WINDOWS_MAPS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    write()
