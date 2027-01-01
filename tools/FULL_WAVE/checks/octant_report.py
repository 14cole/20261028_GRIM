"""Validate the parity savings and rescore fields after rebuilding the kernel."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median

import numpy as np

from .metrics import score
from .rocket_report import read

ROOT = Path('results')


def products(rows):
    methods = list(rows[0]['detail'])
    assert methods[0]=='full' and len(rows)==18
    assert len({(r['name'],r['profile']) for r in rows})==len(rows)
    result = ['Report wall and CPU medians in milliseconds per product, '
              'excluding a warm-up. Setup is in CPU seconds. The last column '
              'compares each result including warm-up with the full convolution '
              'in relative Euclidean norm. Operator storage counts only the '
              'complex Fourier coefficients. Peak process RSS includes all methods '
              'on that input, retained output vectors and Python.','',
              '| Grid | Components | Method | Spectrum MiB | RSS MiB | Setup | Wall ms | CPU ms | Relative |',
              '|:---|:---|:---|---:|---:|---:|---:|---:|---:|']
    for row in rows:
        x = row['detail']
        assert list(x)==methods
        for method,v in x.items():
            dims = row['padded'] if method=='full' else [n//2+1 for n in row['padded']]
            assert v['stored']==int(np.prod(dims))*(6 if row['profile']=='electric' else 9)*16
            assert len(v['cpu'])==len(v['wall'])==row['cycles']
            assert 0.<=v['error']<3.e-13
            size = '×'.join(map(str,row['shape']))
            result.append(f"| {size} | {row['profile']} | {method} | {v['stored']/2**20:.5g} | "
                          f"{row['peak_MiB']:.1f} | {v['setup_cpu']:.5g} | {1.e3*median(v['wall']):.5g} | "
                          f"{1.e3*median(v['cpu']):.5g} | {v['error']:.4g} |")
    result += ['','Ratios per grid use the full spectrum in the same process as denominator. '
               'Report the median of paired CPU ratios and their extremes across the '
               'full set. Sum setup CPU seconds across cases.','',
               '| Method | Setup CPU s | Median ratio | Min | Max | Largest error |',
               '|:---|---:|---:|---:|---:|---:|']
    for m in methods:
        data = [r['detail'] for r in rows]
        ratios = [median(d[m]['cpu'])/median(d['full']['cpu']) for d in data]
        result.append(f"| {m} | {sum(d[m]['setup_cpu'] for d in data):.5g} | {median(ratios):.4f} | "
                      f"{min(ratios):.4f} | {max(ratios):.4f} | {max(d[m]['error'] for d in data):.4g} |")
    return result


def sweeps(rows):
    text = ['## Complete solves','',
            'Use translated dielectric and transformed radial spheres from the '
            '[pruning trials](FFT.md). Increase the largest grid. Retain '
            'the same directions, input shapes and ka. Compare the two co-polarized '
            'channels with the independent series. Give absolute leakage in the '
            'theoretically zero cross channels. Normalize the maximum change of all '
            'complex channels by the full-spectrum peak. Each run uses a fresh process. '
            'Wall and CPU seconds cover the public solve, peak RSS includes interpreter '
            'and reference.','',
            '| Medium | Cells | Method | DOF | Wall s | CPU s | MiB | Residual | Worst dB | Leakage m | ΔF / peak |',
            '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    data = {(r['profile'],r['cells'],r['mode']):r for r in rows}
    assert len(data)==len(rows)
    def read_field(r,key):
        return np.ascontiguousarray(r[key],float).view(complex)
    for name,n,m in sorted(data):
        row = data[name,n,m]
        d = row['detail']
        control = data[name,n,'full']
        assert d['dof']==control['detail']['dof']
        base = read_field(control,'values')
        field = read_field(row,'values')
        ref = read_field(row,'series')
        worst = score(field[:,:2],ref)['worst_dB']
        delta = float(abs(field-base).max()/abs(base).max())
        np.testing.assert_allclose(worst,row['co']['worst_dB'],atol=2.e-13)
        np.testing.assert_allclose(abs(field[:,2:]).max(),row['cross'],atol=1.e-16)
        assert delta<5.e-12
        text.append(f"| {name} | {n} | {m} | {d['dof']:,} | {row['wall']:.3f} | {row['cpu_s']:.3f} | "
                    f"{row['peak_MiB']:.1f} | {d['relative_residual']:.3g} | {worst:.6g} | "
                    f"{row['cross']:.4g} | {delta:.4g} |")
    return text


def main():
    p = ArgumentParser()
    p.add_argument('--panels',action='store_true')
    p.add_argument('--release',action='store_true')
    args = p.parse_args()
    parts = ['panel']
    if not args.panels:
        parts.append('full')
    if args.release:
        parts += ['packed','release']
    files = {k:read(ROOT/f'octant_{k}.jsonl') for k in parts}
    first = files['panel'][0]
    assert all(r['system']=='linux' and r['cpu']==first['cpu'] and r['threads']==1
               for k in parts for r in files[k])
    text = ['# One octant of the volume spectrum','',
            f"Linux x64, {first['cpu']}. One low-priority worker, one BLAS thread, "
            "with other CPU-intensive jobs on a four-core quota. Wall times are "
            "sensitive to contention. CPU time can vary too. Use a different "
            "deterministic complex polarization each cycle, shuffle the order "
            "and reverse it on the next cycle.",'',
            "Full uses the pruned FFT and the complete Fourier dyad at 1d99f87. "
            "Reflect evaluates only nonnegative spatial offsets and temporarily "
            "reflects one axis at a time to form a one-dimensional FFT. Trig "
            "uses type-I cosine or sine transforms for even padded lengths. "
            "Both omit separations beyond the physical grid and reflect tensor entries "
            "and curls using the parity of the component. No target symmetry is required.",'',
            '## Paired products','',*products(files['panel'])]
    if args.release:
        text += ['','## Packaged library','',*products(files['packed'])]
    if not args.panels:
        text += ['',*sweeps(files['full']+files.get('release',[]))]
    text += ['','## Repeat from tools/FULL_WAVE','',
             'GCC builds the test loop for the Linux prototype. The released binaries '
             'use the normal Zig build.','',
             '~~~bash','mkdir -p scratch',
             'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
             'gcc -std=c11 -O3 -fno-math-errno -ffp-contract=off -Wall -Wextra -Werror '
             '-shared -fPIC -o scratch/compact_fft.so checks/compact_fft.c']
    for k,rows in files.items():
        text += ['(']
        for r in rows:
            if k in ('panel','packed'):
                what = f"panel {r['name']} {r['profile']} --cycles {r['cycles']}"
                if k=='packed':
                    what += ' --release'
            else:
                what = (f"solve {r['profile']} {r['cells']} {r['mode']} --count {r['count']} "
                        f"--ka {r['ka']}")
            text.append(f'  nice -n 19 python -m checks.octant_trial {what} || exit')
        text.append(f') >results/octant_{k}.jsonl')
    text += ['python -m checks.octant_report'+(' --panels' if args.panels else '')+
             (' --release' if args.release else ''),'~~~','']
    (ROOT/'OCTANT.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
