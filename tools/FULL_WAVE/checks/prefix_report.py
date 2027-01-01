"""Compare actual transfers and measured time through a corrected substitution."""
from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np
from .metrics import score
from .rocket_report import read


def check(r):
    z,ref = [np.array(r[k]).view(complex) for k in ('values','control')]
    assert z.size==ref.size==r['columns']
    for k,v in score(z,ref).items():
        np.testing.assert_allclose(r[k],v,rtol=3.e-10,atol=1.e-12)
    np.testing.assert_allclose(r['work_s'],sum(r[k] for k in ('stage_s','factor_s','solve_s')))
    assert r['factor_reads']+r['reads']==r['disk']['read_bytes']
    assert r['defect']['final_maximum']<=r['defect']['residual_target']
    assert r['disk']['live_bytes']==0


def write(root=Path('results')):
    rows = read(root/'prefix_trials.jsonl')
    first = rows[0]
    lines = ['# Reading shortened inverse blocks','',
        f"Linux x64 on {first['cpu']}, four-core quota, {first['threads']} BLAS workers per process. "
        f"Replay [the {first['n']:,}-current sector](TREES.md) on the airframe at {first['ghz']:g} GHz "
        f"with the same {first['columns']} independent right sides as in [DEFECT](DEFECT.md). "
        'The control for reaction errors uses all compressed strips with no further truncation '
        'for the inverse. Score the magnitude of each complex reaction against that control '
        'through 40 dB below peak, then score the weaker ones separately. Audit the full '
        'residual of each solved column in double precision against a reload of the stored '
        'input, before any 24-bit encoding or changes to the factorization. These errors '
        'apply to one part of the field on the same grid.','',
        'Before reads full factors, computes a rank cutoff from the right factor and '
        'then loads both factors again as needed. Prefix reads the shorter array directly '
        'when its layout permits. Rows also makes V row contiguous and Q column contiguous '
        'when writing QV. Hint computes the cutoff before storing the operator. Both '
        'combines those two changes with prefix reads. A different array layout can '
        'change the scaling groups with 24-bit packing. A hint applies only to a private '
        'copy of the inverse for a specific tolerance. The accurate residual product '
        'always uses the complete stored factors.','',
        'One process per line. Work is wall seconds from starting the scratch file '
        'transfers through the final projected residual check. Exclude loading the frozen '
        'input and checking the result against the unmodified tree. CPU sums all threads. '
        'Peak process RSS in MiB includes scoring. Reads count bytes copied from the work '
        'file, including reads satisfied from cache. MB is decimal.','',
        '| Method | Bits | Inverse | Write s | Factor s | Solve s | Work s | CPU s | MiB | Factor reads MB | Solve reads MB | Residual | Worst dB | Weak dB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    trials = defaultdict(list)
    for r in rows:
        check(r)
        for k in ('cpu','threads','control','columns','ghz','sector','kind','limit_GB','n','width'):
            assert r[k]==first[k]
        bits = 24 if r['packed'] else 32
        trials[bits,r['tolerance'],r['variant']].append(r)
        lines.append(f"| {r['variant']} | {bits} | {r['tolerance']:g} | {r['stage_s']:.3f} | "
                     f"{r['factor_s']:.3f} | {r['solve_s']:.3f} | {r['work_s']:.3f} | {r['work_cpu']:.3f} | "
                     f"{r['peak_MiB']:.1f} | {r['factor_reads']/1.e6:.3f} | {r['reads']/1.e6:.3f} | "
                     f"{r['full_residual']:.4g} | {r['worst_dB']:.4g} | {r['weak_worst_dB']:.4g} |")
    lines += ['','For each packing and tolerance divide the median before by the median for the stated variant. '
              'Treat small timing differences cautiously. File transfer savings are independent of cache hits.','',
              '| Bits | Inverse | Variant | Repeats | Factor reads ratio | All reads ratio | Work ratio | CPU ratio |',
              '|---:|---:|:---|---:|---:|---:|---:|---:|']
    for (bits,tol,mode),hits in trials.items():
        if mode=='before':
            continue
        control = trials[bits,tol,'before']
        def rate(key):
            return median(r[key] for r in control)/median(r[key] for r in hits)
        for r in hits+control:
            r['total_read'] = r['disk']['read_bytes']
        lines.append(f"| {bits} | {tol:g} | {mode} | {len(hits)} | {rate('factor_reads'):.3f}× | "
                     f"{rate('total_read'):.3f}× | {rate('work_s'):.3f}× | {rate('work_cpu'):.3f}× |")
    lines += ['','## Reproduce from tools/FULL_WAVE','',
        'Run the following or omit everything except the final line to use the committed records.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        'python -m checks.tree_data scratch/tree4.npz --ghz 4 --kind loaded --leaf 1280 --sector 2 --count 128',
        'python -m checks.tree_replay scratch/tree4.npz current --label current --batch 96 --shape 3 --minrows 800',
        '(']
    for r in rows:
        variant,tol = r['variant'],r['tolerance']
        suffix = '' if r['packed'] else ' --plain'
        lines.append(f'  python -m checks.prefix_trial {variant} --threshold {tol:g}{suffix} || exit')
    lines += [') >results/prefix_trials.jsonl','python -m checks.prefix_report','~~~','']
    (root/'PREFIX.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    write()
