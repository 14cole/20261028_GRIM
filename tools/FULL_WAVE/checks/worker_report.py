"""Rebuild the integration ownership study from the individual observations."""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
from statistics import median

from .rocket_report import read
from .worker_trial import METHODS


def write(paths):
    lines = ['# Assigning integration work to CPU cores','',
        'Use the 100 inch finned GRIM rocket, survey settings and the historical ordering. '
        'PEC includes the magnetic test. Loaded uses the two-current 100 + 15j Ω wall. '
        'Take the test leaf just left of the middle of the axial tree. The source leaves '
        'begin immediately to the right except in near, where they start at the test leaf. '
        'Numbered cases take the indicated number of initial test rows. Near uses 128. '
        'Control takes 24 scattered rows. Each method uses the same row and column IDs.','',
        'Row assigns contiguous sets of test currents to workers. Source splits the '
        'column currents instead. Natural assigns consecutive test triangles, spatial '
        'clusters their centroids and band uses reverse Cuthill–McKee on the test '
        'adjacency graph. The last three evaluate each physical triangle pair once. '
        'When two workers contribute to a test current, give each additional '
        'contribution its own row and add them in a fixed order after the barrier.','',
        'All selections use compressed sparse columns. Cache the selected source maps '
        'over the series as in a repeated set of row slabs. Include test selection, '
        'partition, zeroing, native assembly, any worker startup and extra additions. '
        'The ratio of visits to distinct pairs measures duplication. Extra gives the '
        'private complex rows in MB. Report medians over shuffled trials and high '
        'process MiB including control and preceding trials in the same process. '
        'Compare all entries against the original one-thread operator. Relative is '
        'the Frobenius change and peak is the largest change divided by the largest '
        'entry magnitude. These are matrix comparisons only.','']
    repeat = []
    for path in paths:
        rows = read(path)
        groups = defaultdict(list)
        for r in rows:
            assert r['system']=='linux'
            key = r['kind'],r['ghz'],r['tiles'],r['workers'],r['serial'],r['repeats']
            groups[key].append(r)
        cmds = []
        for (law,g,tiles,w,serial,cycles),data in groups.items():
            init = data[0]
            tests = list(dict.fromkeys(r['test'] for r in data))
            assert len(data)==len(tests)*cycles*len(METHODS)
            descr = (f'Serial pilot with {w} partitions. One low-priority worker '
                     'shared the machine with the fine beveled coating job. Do not '
                     'interpret the pilot as parallel throughput.' if serial else
                     f'Full parallel calls using {w} native workers.')
            lines += [f'## {law}, {g:g} GHz, {tiles} source leaves, {cycles} trials','',
                f"Linux x64, {init['cpu']}, four-core quota. {descr} "
                f"{init['dof']:,} currents in {init['strips']} strips. "
                f"{init['columns']:,} columns in the first rectangle.",'',
                '| Rows | Method | Visits | Slowest group, pairs | Extra MB | Wall s | CPU s | Wall ratio | CPU ratio | MiB | Relative | Peak |',
                '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
            for test in tests:
                for name in METHODS:
                    records = [r for r in data if r['test']==test and r['method']==name]
                    assert sorted(r['cycle'] for r in records)==list(range(cycles))
                    r = records[0]
                    high = lambda k:max(s[k] for s in records)
                    med = lambda k:median(s[k] for s in records)
                    if name=='row':
                        base,cpu = med('wall_s'),med('cpu_s')
                    assert max(high('relative'),high('change'))<=1.e-12
                    lines.append(f"| {test} | {name} | {r['pairs']/r['unique']:.3f} | "
                        f"{r['max_pairs']:,} | {r['extra_bytes']*1.e-6:.3f} | "
                        f"{med('wall_s'):.5f} | {med('cpu_s'):.5f} | "
                        f"{base/med('wall_s'):.3f}× | {cpu/med('cpu_s'):.3f}× | "
                        f"{high('peak_MiB'):.1f} | {high('relative'):.3g} | {high('change'):.3g} |")
            lines.append('')
            cmd = 'nice -n 19 ' if serial else ''
            cmd += f'python -m checks.worker_trial {law} {g:g} --tiles {tiles} --workers {w}'
            cmd += f' --tests {" ".join(tests)} --repeats {cycles}'+(' --serial' if serial else '')
            cmds.append(cmd+' || exit')
        n, = {r['threads'] for r in rows}
        repeat += [f'export OPENBLAS_NUM_THREADS={n} OMP_NUM_THREADS={n} MKL_NUM_THREADS={n}',
                   '(',*cmds,') >'+path.as_posix()]
    lines += ['## Reproduce','',', '.join(f'[{p.name}]({p.name})' for p in paths)+'.','',
              '~~~bash','mkdir -p scratch',*repeat,
              'python -m checks.worker_report '+' '.join(p.as_posix() for p in paths),'~~~','']
    Path('results/WORKERS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    a = ArgumentParser(description=__doc__)
    a.add_argument('paths',type=Path,nargs='+')
    write(a.parse_args().paths)
