"""Check every sector reaction and display paired changes across all orders."""
from pathlib import Path
from statistics import median
import numpy as np

from .inverse_repeat import METHODS,ORDERS,GAIN,REQUIRED
from .rocket_report import read
from .warm_report import audit


def compare(rows):
    cpu, = {r['cpu'] for r in rows}
    control = rows[0]['control']
    assert [(r['batch'],r['position'],r['selection']) for r in rows]==[
        (i,j,METHODS[key]) for i,order in enumerate(ORDERS,1) for j,key in enumerate(order)]
    for r in rows:
        audit(r)
        np.testing.assert_array_equal(control,r['control'])
        assert (r['system'],r['threads'],r['n'],r['columns'],r['tolerance'])==('linux',4,18756,128,.03)
        d = r['defect']
        assert d['final_maximum']<=d['residual_target']
    lines = ['# Does the smaller inverse help when the time measurements alternate?','',
        f'Linux x64, {cpu}. Four native and BLAS workers on a four-core quota. '
        'One process per trio. Use all permutations on the same loaded sector of the '
        'four GHz rocket as [the broader trial](THINNER.md). Take a clean copy of the '
        'tree from RAM for each method, write packed scratch blocks and use the same '
        '128 incident columns and retained operator. Recheck full currents in double '
        'precision and score all 128 reactions after each solve. MiB is the largest '
        'process peak across the trio, including input copies and checks. Brief checks '
        'and report generation also shared the machine.','',
        'P uses leading rows. O orders rows by energy first. L takes the leading '
        'trim and diagonalizes the remaining covariance. Use the 0.03 inverse '
        'tolerance for all three. The accurate operator has the original tolerance '
        'for residual products. All times omit file preparation and the final '
        'independent check. CPU is summed over workers. Changes in dB are against '
        'the retained accurate reaction of this one sector.','',
        '| Order | Method | Factor s | Solve s | Total s | CPU s | Peak MiB | Factor MB | Residual | Worst dB | Weak dB |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    trios = []
    for i,order in enumerate(ORDERS):
        group = rows[3*i:3*i+3]
        trios.append({r['selection']:r for r in group})
        peak = max(r['peak_MiB'] for r in group)
        for r in group:
            lines.append(f"| {order} | {r['selection']} | {r['factor_s']:.3f} | {r['solve_s']:.3f} | "
                         f"{r['wall_s']:.3f} | {r['ticks']:.3f} | {peak:.1f} | {r['factor_bytes']/1.e6:.2f} | "
                         f"{r['full_residual']:.3g} | {r['worst_dB']:.5g} | {r['weak_worst_dB']:.5g} |")
    lines += ['','## Decision criterion','',
        f"Require a paired median reduction of at least {100*GAIN:.0f}% for both "
        f"elapsed time and CPU, and wins on both in at least {REQUIRED} of {len(ORDERS)} "
        'trios to justify further testing. Compute each reduction relative to the '
        'prefix in its own trio before taking medians. [Numerical records](inverse_repeat.jsonl).','',
        '| Method | Paired wall savings | Paired CPU savings | Wins | Advance |',
        '|:---|---:|---:|---:|:---|']
    for name in ('order','leading'):
        wall,cpu = [[1.-p[name][metric]/p['prefix'][metric] for p in trios]
                    for metric in ('wall_s','ticks')]
        wins = sum(a>0 and b>0 for a,b in zip(wall,cpu))
        advance = wins>=REQUIRED and min(median(wall),median(cpu))>=GAIN
        lines.append(f"| {name} | {median(wall):.2%} | {median(cpu):.2%} | {wins} | "
                     f"{'yes' if advance else 'no'} |")
    lines += ['','## Repeat in tools/FULL_WAVE','',
        'Create the sector file and accurate solution as in [THINNER](THINNER.md). '
        'The final command needs only the retained records.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        'for batch in '+' '.join(str(i+1) for i in range(len(ORDERS)))+'; do',
        '  python -m checks.inverse_repeat "$batch" || exit',
        'done >results/inverse_repeat.jsonl','python -m checks.inverse_repeat_report','~~~','']
    return '\n'.join(lines)


if __name__=='__main__':
    base = Path('results')
    (base/'REPEATED.md').write_text(compare(read(base/'inverse_repeat.jsonl')),encoding='utf8')
