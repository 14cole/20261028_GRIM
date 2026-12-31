"""Calculate single-grid and extrapolation errors for the partitioned cylinder."""
from pathlib import Path
import csv
import itertools
import sys

import numpy as np
from .partition import THETA,field
from .rocket_report import read
from .metrics import score


def run(files):
    rows = [r for f in files for r in read(f)]
    if len({(r['cpu'],r['threads'],r['system']) for r in rows})!=1:
        raise ValueError('Use a common platform and thread count')
    control,check = rows[:2]
    truth = np.load(field('surface'))[:,:2]
    peak = np.abs(truth).max()
    data = {r['tag']:np.load(field(r['tag']))[:,:2] for r in rows[1:]}
    if not all(np.isfinite(value).all() for value in data.values()):
        raise ValueError('Nonfinite values')
    with Path('results/PARTITION.md').open('w',encoding='utf-8') as out, \
            Path('results/partition_errors.csv').open('w',newline='') as raw:
        def line(t=''):
            print(t,file=out)
        w = csv.writer(raw,lineterminator='\n')
        w.writerow(['trial','polar_deg','channel','dB_relative_to_ref_peak','signed_dB','complex_diff_m'])
        line('# Two lossy materials meeting on a disk')
        line()
        line(f"At {control['ghz']:g} GHz, compare a direct surface solve and an independent "
             "Cartesian volume discretization of the same polygonal cylinder. See "
             "[the geometry and material constants](../checks/ghost_compare.py) under partition. "
             "GHOST requires a metal core here, so use fine cyclic transmission fields as "
             "a **numerical comparison**, without a known exact solution. Score every VV and HH "
             "at 15° intervals including the two end views. Use a joint peak and a −40 dB cutoff. "
             "See [all individual changes](partition_errors.csv) including weak views.")
        line()
        line(f"{control['system'].capitalize()} x64 on {control['cpu']}, {control['threads']} thread. "
             "Each row with a runtime is a fresh process. Other benchmarks used the CPU concurrently. "
             "Individual-grid seconds include geometry and the complete sweep. Extrapolation rows use "
             "the two saved fields and require both solves. Each volume solve emitted warnings.")
        line()
        line('| Run | Unknowns | s | MiB | Through floor | Within 1 dB | >3 dB | Worst dB | Polar angle and channel | Weak | Weak >3 | Weak worst dB | Complex / peak |')
        line('|:---|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|---:|')
        def emit(tag,values,r=None):
            d = score(values,truth)
            i,j = divmod(d['index'],2)
            channel = ('VV','HH')
            cost = (f"{r['details']['dof']} | {r['seconds']:.2f} | {r['peak_MiB']:.1f}"
                    if r else '– | – | –')
            line(f"| {tag} | {cost} | {d['above_floor']} | {d['pct_1dB']:.2f}% | {d['over_3dB']} | "
                 f"{d['worst_dB']:.4f} | {THETA[i]:g}° {channel[j]} | {d['looks']-d['above_floor']} "
                 f"| {d['weak_over_3dB']} | {d['weak_worst_dB']:.4f} | {d['relative_complex_peak']:.5g} |")
            for l,k in np.ndindex(values.shape):
                ref = truth[l,k]
                w.writerow([tag,THETA[l],channel[k],f'{20*np.log10(abs(ref)/peak):.7g}',
                            f'{20*np.log10(abs(values[l,k])/abs(ref)):.7g}',f'{abs(values[l,k]-ref):.7g}'])
        for r in rows[1:]:
            emit(r['tag'],data[r['tag']],r)
        for a,b in itertools.pairwise(rows[2:]):
            n,m = [r['options']['volume_cells'] for r in (a,b)]
            f,g = data[a['tag']],data[b['tag']]
            for order in (1,2):
                factor = 1./((m/n)**order-1.)
                emit(f'{n} to {m}, order {order}',g+factor*(g-f))
        line()
        line(f"The fine surface reference used {control['details']['dof']} currents, "
             f"{control['seconds']:.2f} s and {control['peak_MiB']:.1f} MiB. Its relative linear residual "
             f"was {control['details']['relative_residual']:.4g}. Its maximum difference from standard "
             f"was {check['worst_dB']:.4f} dB above the cutoff. Both surface solves used {control['sides']} "
             "sides. The volume labels give cells across the longest dimension. Extrapolate complex F "
             "linearly in cell width (order 1) or its square (order 2). These are sensitivity checks "
             "using all adjacent pairs. The formal boundary order is uncertain.")
        line()
        line('## Reproduce from tools/FULL_WAVE')
        line()
        line('```bash')
        line('export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1')
        for filename in files:
            for i,r in enumerate(read(filename)):
                args = r['tag']
                if r['tag']=='surface':
                    args+=' --high'
                else:
                    cells = r['options'].get('volume_cells')
                    args+=(' --cells '+str(cells) if cells else '')+' --reference surface'
                line(f"python -m checks.partition {args} {'>>' if i else '>'} {filename}")
        line('python -m checks.partition_report '+' '.join(files))
        line('```')


if __name__=='__main__':
    run(sys.argv[1:] or ['results/partition.jsonl','results/partition_large.jsonl'])
