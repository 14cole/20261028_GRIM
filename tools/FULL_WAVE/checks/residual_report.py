"""Report full-column residuals, reaction errors, current changes and time."""
from pathlib import Path

import numpy as np

from .metrics import score
from .residual_basis import METHODS
from .rocket_report import read


ROOT = Path('results')
SOURCE = ROOT/'residual_basis.jsonl'


def evaluate(rows):
    reference = np.array(rows[0]['control'],float).view(complex)
    for r in rows:
        np.testing.assert_array_equal(reference,np.array(r['control'],float).view(complex))
        a = np.array(r['values'],float).view(complex)
        for key,value in score(a,reference).items():
            np.testing.assert_allclose(r[key],value,rtol=1.e-8,atol=2.e-11)
        z = r['defect']
        assert z['columns']==r['columns']==128 and r['sector']==2 and r['n']==18756
        assert z['final_maximum']<=z['residual_target']
        if r['selection'] in ('eigen','subset','project'):
            assert z['corrected_columns']==sum(d['kept'] for d in r['directions'])
        assert r['memory'][0]['decoded']>0 and r['disk']['live_bytes']==0


def write():
    rows = read(SOURCE)
    evaluate(rows)
    cpu, = {r['cpu'] for r in rows}
    settings = {(m,t,j) for m in METHODS for t in (.01,.03) for j in (1,2)}
    assert len(rows)==len(settings) and settings=={(r['selection'],r['tolerance'],r['trial']) for r in rows}
    assert all(r['threads']==4 and r['system']=='linux' for r in rows)
    lines = ['# Do nearby illuminations share a smaller correction space?','',
        f'Linux x64, {cpu}, four native workers and four BLAS threads on a four-core quota. '
        'Lower-priority checks and input trials shared the machine. '
        'Use the 18,756-current reciprocal impedance sector at 4 GHz from [TREES](TREES.md). '
        'The control is the same sector with its full factor. This test measures the '
        'numerical error in that sector, without an estimate of the physical mesh error. '
        'Use the [decoded residual matrix](WARM.md). Reverse the order on the second pass. '
        'Wall and CPU include factor and solve and exclude the initial replay load and the '
        'independent all-row check. MiB is peak process RSS including that check.','',
        'Form residuals for 128 columns at once. Scale each column by the inverse norm of '
        'its excitation. **standard** applies the full correction. **observe** measures '
        'singular directions from the small complex Hermitian Gram matrix but otherwise '
        'takes the same steps. **eigen** discards the largest low-energy tail whose predicted '
        'omission on each individual column stays below 35% of the final residual target. '
        '**subset** skips individual columns already under that threshold. **project** '
        'uses the eigen directions and an extra minimum-residual fit over the first '
        'correction images. All methods reapply the original operator to the final currents. '
        '[Full spectra, residuals, control and reaction values](residual_basis.jsonl).','',
        '## Work and time','',
        'Correction columns exclude the initial block solve. Basis includes assembling the small '
        'Gram matrix and forming the reduced right-hand sides where used. Pass identifies '
        'the experiment order.','',
        '| Method | t | Pass | Columns | Products | Basis s | Factor s | Solve s | Wall s | CPU s | MiB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        z = r['defect']
        basis = sum(d['seconds'] for d in r['directions'])
        lines.append(f"| {r['selection']} | {r['tolerance']:g} | {r['trial']} | "
                     f"{z['corrected_columns']} | {z['products']} | {basis:.4f} | {r['factor_s']:.3f} | "
                     f"{r['solve_s']:.3f} | {r['wall_s']:.3f} | {r['ticks']:.3f} | {r['peak_MiB']:.1f} |")
    lines += ['','## Residual and reaction accuracy','',
        'Compare all columns, tracking the worst relative current change and the worst absolute '
        'complex reaction change divided by the control peak. Split the dB errors at 40 dB '
        'below that peak. Reload the unmodified saved sector for the all-row check.','',
        '| Method | t | Pass | First residual | Final | All rows | Projection | Current | Reaction | Max dB | Weak dB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        z = r['defect']
        lines.append(f"| {r['selection']} | {r['tolerance']:g} | {r['trial']} | {z['initial_maximum']:.4g} | "
                     f"{z['final_maximum']:.4g} | {r['full_residual']:.4g} | {r['projected']:.4g} | "
                     f"{r['current_change']:.4g} | {r['relative_complex_peak']:.4g} | {r['worst_dB']:.6g} | "
                     f"{r['weak_worst_dB']:.6g} |")
    lines += ['','## Width versus fraction of the final residual tolerance','',
        'Observe mode before each correction on pass one. The columns at the right give '
        'the number of singular directions needed to respect the indicated error allowance '
        'for each excitation simultaneously.','',
        '| t | Step | Active at 35% | 10% | 35% | 70% | 95% | 300% | 1,000% |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        if r['selection']=='observe' and r['trial']==1:
            for i,d in enumerate(r['directions']):
                lines.append(f"| {r['tolerance']:g} | {i+1} | {d['active']} | "
                             +' | '.join(map(str,d['bounds']))+' |')
    lines += ['','## Reproduce','',
        'Use the same sector-generation commands as [THINNER](THINNER.md). '
        'The last line rescores the archived reactions alone.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4','mkdir -p scratch',
        'python -m checks.tree_data scratch/tree4.npz --ghz 4 --kind loaded --leaf 1280 --sector 2 --count 128',
        'python -m checks.tree_replay scratch/tree4.npz current --label current --batch 96 --shape 3 --minrows 800',
        '(']
    for r in rows:
        lines.append(f"  python -m checks.residual_basis {r['selection']} --tolerance {r['tolerance']:g} "
                     f"--trial {r['trial']} || exit")
    lines += [') >'+str(SOURCE),'python -m checks.residual_report','~~~','']
    (ROOT/'RESIDUAL_BASIS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    write()
