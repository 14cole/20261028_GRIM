"""Check all variants of a far integration over the same physical rows."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median

from .pair_kernel import PIN,NAMES
from .rocket_report import read


def write(files):
    out = ['# Selecting the scatter path and radial denominator','',
       f'On this branch at `{PIN}`, keep the same three-by-three far quadrature, '
       'panel order, near and self terms. Original selects electric or dual currents '
       'in the vector routine. Fixed specializes that choice and the gradient at '
       'compile time. Signed adds a table of the single signed destination of each '
       'active half, falling back when any half has several destinations. Divide '
       'uses Fixed and a single reciprocal of the square root to form both 1/R '
       'and 1/R². Newton instead uses the AVX-512 reciprocal square-root estimate '
       'and two Newton steps for eight lanes, the Divide form for four. Joint uses '
       'both Newton and Signed. The tested ranges are finite. Neither roundoff nor '
       'cost outside them is established here.','',
       'Use the 100 inch rocket, historical survey ordering, four-core quota on Linux x64. The larger panels shared the host with low-priority development tests. '
       'Take a contiguous axial slab starting at the middle of the physical tests or '
       'evenly spaced rows from the whole body (sample). Use all source columns, or '
       'when a width is specified take that many starting at the middle. Loaded '
       'means a 100 + 15j Ω impedance with two currents. Mini uses one low-priority '
       'worker during the revised 4 GHz external comparison. Take the median of '
       'shuffled trials after loading the panel cache against the portable kernel. '
       'Order starts with Original in the first cycle. Native and BLAS worker counts '
       'are equal. CPU and wall seconds cover one submatrix, including output and '
       'map preparation. RSS in MiB includes the retained reference, the first '
       'Original of the given width and scoring. Each set of rectangles starts a '
       'new process.','',
       'Check all complex entries against Original at the same width and against the '
       'portable path with the batched quadrature disabled. Report relative Frobenius '
       'and absolute maximum differences. These are kernel checks. There is no field '
       'or mesh error measure here.']
    commands = []
    for path in files:
        groups = {}
        for r in read(path):
            a = r['args']
            assert r['revision']==PIN and a['threads']==r['threads'] and r['system']=='linux'
            assert all(r[key]['relative']<3.e-12 for key in ('scalar','change'))
            groups.setdefault((a['kind'],a['ghz'],a['shape'],a['width']),[]).append(r)
        commands.append('(')
        for group in groups.values():
            first = group[0]
            a = first['args']
            assert all(all(r[k]==first[k] for k in ('args','dof','columns','cpu')) for r in group)
            n = a['threads']
            out.extend(['',f"## {a['kind']} {a['ghz']:g} GHz {a['shape']} on {n} worker(s)",'',
                f"{first['cpu']}. {first['dof']:,} currents, {a['rows']} rows × {first['columns']:,} "
                f"columns. {a['cycles']} cycles per lane count.",'',
                '| Lanes | Variant | Wall s | CPU s | CPU ratio | MiB | Original rel | Original max | Portable rel | Portable max |',
                '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|'])
            assert len(group)==len(NAMES)*len(a['lanes'])*a['cycles']
            for lane in a['lanes']:
                for m in NAMES:
                    sub = [r for r in group if r['method']==m and r['lane']==lane]
                    assert sorted(r['cycle'] for r in sub)==list(range(a['cycles']))
                    wall,cpu = [median(r[k] for r in sub) for k in ('assembly_s','worker_s')]
                    if m=='original':
                        standard = cpu
                    errors = ' | '.join(format(max(r[k][v] for r in sub),'.3g')
                                        for k in ('change','scalar') for v in ('relative','peak'))
                    out.append(f"| {lane} | {m} | {wall:.4f} | {cpu:.4f} | {standard/cpu:.3f}× | "
                               f"{max(r['peak_MiB'] for r in sub):.1f} | {errors} |")
            priority = 'nice -n 19 ' if n==1 else ''
            commands.append(f"  OPENBLAS_NUM_THREADS={n} MKL_NUM_THREADS={n} OMP_NUM_THREADS={n} "
                f"{priority}python -m checks.pair_trial {a['kind']} {a['ghz']:g} --threads {n} "
                f"--cycles {a['cycles']} --rows {a['rows']} --shape {a['shape']} --width {a['width']} "
                "--lanes "+' '.join(map(str,a['lanes']))+" || exit")
        commands.append(') >'+path)
    out += ['','## Reproduce in tools/FULL_WAVE','',
        'Developer test. Use Zig 0.13.0 and a host with the tested vector widths. '
        'Require the pinned commit in local Git history. The script builds a separate '
        'library under scratch. The shipped solver never loads these experiments.','',
        '~~~bash',f'git cat-file -e {PIN} || git fetch --no-tags origin {PIN}',
        'python -m checks.pair_kernel',*commands,'python -m checks.pair_report '+' '.join(files),'~~~','']
    Path('results/SCATTER.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    write(p.parse_args().files)
