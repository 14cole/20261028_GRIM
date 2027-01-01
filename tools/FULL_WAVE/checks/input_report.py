"""Compare loading the same gridded patch across reader versions and encodings."""
from pathlib import Path
from statistics import median

from .input_trial import PATHS
from .rocket_report import read


def write():
    root = Path('results')
    groups = {stage:read(root/f'input_{stage}.jsonl') for stage in ('before','poll','bulk')}
    cpu, = {r['cpu'] for rows in groups.values() for r in rows}
    lines = ['# Loading finely tessellated CAD surfaces','',
        f'Linux x64, {cpu}, one lower-priority worker on a shared four-core quota. '
        'The same patch has 256 by 256 quadrilaterals with integer coordinates, split '
        'into 131,072 triangles. Binary and text STL store all triangles. Indexed '
        'FACET stores zero-based point IDs and quads. The multipart FACET uses '
        'one-based connectivity and two materials. Check a digest of **all** '
        'float64 coordinates, int64 block indices and names against generated source '
        'arrays, including triangle order and the diagonal split. The three unlabeled '
        'versions must agree exactly. There is no field solve.','',
        'Wall and CPU are median seconds across three fresh processes after imports. '
        'MiB is the largest process peak including checks. Polls count calls to a stop '
        'callback returning false. Errors count differing arrays or labels. '
        'Timing variations include changes in shared CPU load.','',
        '* [Before](input_before.jsonl) uses Python lists for text input and validates '
        'the surface with whole arrays.',
        '* [Poll](input_poll.jsonl) adds stop checks in read loops, slab reads and area '
        'checks, and flat double arrays for the text formats.',
        '* [Bulk](input_bulk.jsonl) keeps the stop checks, packs each FACET point once, '
        'copies its bytes for each corner and reduces each coordinate separately.','',
        '| File | Version | File MB | Wall s | CPU s | Peak MiB | Polls | Errors |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|']
    for stage,rows in groups.items():
        assert [(r['format'],r['trial']) for r in rows]==[(k,i) for i in (1,2,3) for k in PATHS]
        assert all(r['source']==stage and r['threads']==1 and r['system']=='linux' for r in rows)
        assert len({r['sha256'] for r in rows if r['format']!='parts'})==1
    for kind in PATHS:
        selected = {k:[r for r in v if r['format']==kind] for k,v in groups.items()}
        assert len({r['sha256'] for a in selected.values() for r in a})==1
        for stage,items in selected.items():
            size, = {r['file_bytes'] for r in items}
            polls, = {r['polls'] for r in items}
            assert (polls==0)==(stage=='before')
            lines.append(f"| {kind} | {stage} | {size/1.e6:.3f} | "
                         f"{median(r['elapsed'] for r in items):.4f} | {median(r['ticks'] for r in items):.4f} | "
                         f"{max(r['peak_MiB'] for r in items):.1f} | {polls} | 0 |")
    lines += ['','## Repeat in tools/FULL_WAVE','',
        'Use the code at `0ad9ee4` for `before`, `4b33ddf` for `poll` and current '
        'code for `bulk`. Set the tag accordingly and run the loop in each checkout. '
        'Keep the records together to rescore with the final two commands on current code. '
        'Tests include cancellation inside STL, indexed FACET, classic Exodus and HDF5 Exodus.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'tag=bulk','python -m checks.input_trial prepare','for trial in 1 2 3; do',
        '  for kind in binary ascii indexed parts; do',
        '    nice -n 19 python -m checks.input_trial "$kind" "$tag" --trial "$trial" || exit',
        '  done','done >"results/input_$tag.jsonl"','python -m checks.input_report',
        'python -m unittest checks.test_files','~~~','']
    (root/'INPUT.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    write()
