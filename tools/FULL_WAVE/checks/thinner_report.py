"""Compare different low-rank approximations used only by the inner solver."""
from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np

from .rocket_report import read
from .warm_report import audit


def table():
    root = Path('results')
    path = root/'thinner.jsonl'
    rows = read(path)
    cpu, = {r['cpu'] for r in rows}
    direct = np.array(rows[0]['control']).view(complex)
    by_case = defaultdict(list)
    lines = ['# Selecting the subspace for a cheaper inverse', '',
        f'Linux x64 on {cpu}, four workers on a four-core quota. '
        'Use the [loaded rocket sector](TREES.md), 18,756 currents at 4 GHz, '
        'with the same 128 incident and receive columns and the same retained '
        'accurate operator. Write the original strips to packed scratch storage '
        'before timing. Allow 0.85 GB to keep decoded original blocks after '
        'factorization. Each solve includes full defect correction and the '
        'independent projected residual. Every row runs in a fresh process. '
        'Short lower-priority checks shared this host. Timing scatter between repetitions '
        'can exceed the differences between methods. Compare widths and factor bytes too.', '',
        'On a compressed strip QV try to remove a relative Frobenius norm of '
        'at most half the inverse tolerance t from V. This is a cost rule. '
        'The columns of Q from successive batches need not be orthogonal. '
        'Check physical currents against the original operator separately. '
        'None of the methods shortens the residual product.', '',
        '* Prefix takes leading rows of V. Order sorts them by decreasing energy.',
        '* Full diagonalizes VVᴴ in double precision and rotates Q and V into the '
        'leading range. Leading and quarter first spend 4% and 25% of the squared '
        'budget on trimming the tail, then use only the remaining budget for '
        'the Hermitian eigenproblem.',
        '* Sample uses the leading trim and trains the rotation on uniformly '
        'spaced columns. Check captured energy on all columns. In each rotation '
        'trial keep the ordinary prefix when it has no more rows. The rotated '
        'pieces occupy extra memory until used at their parent.', '',
        'Factor includes selection and merging. Step counts applications of the '
        'inverse after the initial solve. Total and CPU are seconds for factor '
        'and solve. Peak MiB counts the full process, including input and the '
        'subsequent independent check against all original strips in complex '
        'double precision. Factor MB is the retained factor only. Compare '
        'reaction magnitudes to the original accurate factor, through and below '
        'the 40 dB floor. A reaction of one symmetry sector is only part of '
        'the final scattered field.', '',
        '| t | Method | Rep | Width | Step | Setup s | Factor s | Solve s | Total s | CPU s | Peak MiB | Factor MB | Residual | Worst dB | Weak dB |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        audit(r)
        np.testing.assert_array_equal(direct,np.array(r['control']).view(complex))
        assert r['threads']==4 and r['system']=='linux' and r['columns']==128 and r['n']==18756
        d = r['defect']
        assert d['final_maximum']<=d['residual_target']
        name,t = r['selection'],r['tolerance']
        by_case[t,name].append(r)
        lines.append(f"| {t:g} | {name} | {r['trial']} | {d['retained_width']:,} | "
            f"{d['max_corrections']} | {d['setup_s']:.3f} | {r['factor_s']:.3f} | "
            f"{r['solve_s']:.3f} | {r['wall_s']:.3f} | {r['ticks']:.3f} | "
            f"{r['peak_MiB']:.1f} | {r['factor_bytes']/1.e6:.2f} | {r['full_residual']:.3g} | "
            f"{r['worst_dB']:.5g} | {r['weak_worst_dB']:.5g} |")
    lines += ['','## Comparison with the prefix at the same inverse tolerance','',
        'Use medians for time and width, the maximum for errors and memory. '
        'Speed divides prefix time by method time. Current is the largest relative '
        'column difference from the retained current solution. See the '
        '[records](thinner.jsonl) for all reaction values, CPU times and residuals.', '',
        '| t | Method | Trials | Width | Wall s | Speed | CPU s | CPU ratio | MiB | Current | Worst dB | Weak dB |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for (t,name),group in by_case.items():
        base = by_case[t,'prefix']
        def summary(key):
            return median(r[key] for r in group)
        def ratio(key):
            return median(r[key] for r in base)/summary(key)
        def largest(key):
            return max(r[key] for r in group)
        width = median(r['defect']['retained_width'] for r in group)
        lines.append(f"| {t:g} | {name} | {len(group)} | {width:,} | {summary('wall_s'):.3f} | "
            f"{ratio('wall_s'):.3f}× | {summary('ticks'):.3f} | {ratio('ticks'):.3f}× | "
            f"{largest('peak_MiB'):.1f} | {largest('current_change'):.3g} | "
            f"{largest('worst_dB'):.5g} | {largest('weak_worst_dB'):.5g} |")
    lines += ['','## Repeat from tools/FULL_WAVE','',
              'Use the last line for offline rescoring.','',
              '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
              'mkdir -p scratch',
              'python -m checks.tree_data scratch/tree4.npz --ghz 4 --kind loaded --leaf 1280 --sector 2 --count 128',
              'python -m checks.tree_replay scratch/tree4.npz current --label current --batch 96 --shape 3 --minrows 800',
              '(']
    for r in rows:
        lines.append(f"  python -m checks.thinner {r['selection']} --tolerance {r['tolerance']:g} "
                     f"--trial {r['trial']} || exit")
    lines += [') >'+str(path),'python -m checks.thinner_report','~~~','']
    (root/'THINNER.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    table()
