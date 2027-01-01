"""Report optional approximate inverse and quadratic correction experiments."""
from argparse import ArgumentParser
from pathlib import Path

from .rocket_report import read


def write(files):
    all_runs = [d for f in files for d in read(f)]
    host, = {(d['cpu'],d['threads'],d['system']) for d in all_runs}
    ghz,n,nrhs = [(d['ghz'],d['n'],d['columns']) for d in all_runs][0]
    assert all((d['ghz'],d['n'],d['columns'])==(ghz,n,nrhs) for d in all_runs)
    rows = [r for r in all_runs if r['case']=='stationary']
    out = ['# A stationary reaction with inexact currents','',
           f'{host[2].capitalize()} x64 on {host[0]}, four-core quota, {host[1]} BLAS threads. '
           f'The {ghz:g} GHz full-rank diagonals and compressed strips are frozen at the input '
           f'of [the factorization experiment](TREES.md), with {n:,} currents in the largest '
           f'loaded sector and {nrhs} right sides. This is a test of the inverse on one sector. '
           'The reaction is only one contribution to a coherent sum. It cannot certify a '
           'sweep on the full mesh. A short lower-priority report check shared the host '
           'during the first two cases.','',
           '## Test','',
           'Write A for the stored transpose-symmetric sector including the orbit weights. '
           'For monostatic excitation and the same analyzed polarization the receive vector '
           'equals the weighted right side b. With y approximating x = A⁻¹b, set r = b − Ay. '
           'The error in bᵀy is xᵀr. The error in bᵀy + yᵀr is (x − y)ᵀ A (x − y). There '
           'is no conjugation. The second expression can be accurate with a much coarser '
           'factor. It still requires a product with the original A. A weak reaction is '
           'sensitive even to this quadratic error.','',
           'For a positive tolerance t, remove as many trailing directions of each strip '
           'Q V as leave the omitted rows of V with at most t/2 of its Frobenius norm. '
           'Keep at least one direction. The row test is a heuristic on this representation. '
           'Use t as the tolerance in the subsequent merges. Zero retains the original '
           'input and its merge tolerance. Attempt a packed transpose-symmetric diagonal '
           'factor at 768 unknowns and fall back to full pivoted LU within the leaf. '
           'All solves use single-precision factors. Retain an untouched copy of all '
           'strips for the residual. Multiply either in single or in double.','',
           '## Cost of the factor','',
           'Each trial is a fresh process. Wall and CPU start after reading the input and '
           'control. Setup includes truncation and factorization. MB is decimal, total '
           'for the original strips and the inverse separately. Peak MiB is process high '
           'water, including duplicate input and the final independent all-row audit '
           'after the timed steps. Defect is that audit in double at the last step.','',
           '| t | Products | Batch | Strip columns kept | Setup s | CPU s | Input MB | Factor MB | Max rank | MiB | Defect |',
           '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        kept = (f"{r['kept_columns']:,}/{r['input_columns']:,}" if 'kept_columns' in r else 'all')
        out.append(f"| {r['tolerance']:g} | {r['precision']} | {r['batch']} | {kept} | "
                   f"{r['setup_s']:.3f} | {r['setup_cpu_s']:.3f} | {r['full_bytes']/1.e6:.1f} | "
                   f"{r['factor_bytes']/1.e6:.1f} | {r['max_rank']:,} | {r['peak_MiB']:.1f} | "
                   f"{r['full_residual']:.3g} |")
    for r in all_runs:
        if r['case']=='refused':
            out.append(f"\nAt t = {r['tolerance']:g}, {r['precision']} products, stopped after "
                       f"{r['seconds']:.3f} s at {r['peak_MiB']:.1f} MiB. {r['reason']}")
    out += ['','## All reactions','',
            'Step zero starts from the first solve. Each extra step solves for the most recent '
            'residual, adds the correction in double precision and applies the complete stored '
            'matrix again. Solve and evaluation columns give the current step. Total and CPU '
            'are cumulative from the start of setup. RSS through the step includes the retained '
            'strips. Report the maximum relative residual and current change per incident column. '
            'Compare raw and corrected magnitudes to the original reference in [TREES](TREES.md). '
            'Split the columns at 40 dB below its joint peak. Δ is maximum absolute complex error '
            'relative to that peak for the stationary value.','',
            '| t | Product | Step | Solve s | Eval s | Total s | CPU s | MiB | Residual | Current | Raw dB | Weak raw | Stationary dB | Weak stationary | Δ |',
            '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        assert len(r['steps'])==r['corrections']+1
        for i,s in enumerate(r['steps']):
            assert s['iteration']==i
            a,b = s['raw'],s['stationary']
            out.append(f"| {r['tolerance']:g} | {r['precision']} | {i} | {s['solve_s']:.3f} | "
                       f"{s['evaluation_s']:.3f} | {s['elapsed_s']:.3f} | {s['cpu_s']:.3f} | "
                       f"{s['peak_MiB']:.1f} | {s['largest_residual']:.3g} | {s['current_change']:.3g} | "
                       f"{a['worst_dB']:.4g} | {a['weak_worst_dB']:.4g} | {b['worst_dB']:.4g} | "
                       f"{b['weak_worst_dB']:.4g} | {b['relative_complex_peak']:.4g} |")
    out += ['','## Cost at a common reaction threshold','',
            'Take the first step passing each limit for each factor. Require both dB maxima '
            'to pass. This comparison has the benefit of a known reaction. A field calculation '
            'would have to choose a stopping rule without that information. Changes in the '
            'current columns still matter for interior fields and transferred waves. '
            'The raw times include the full check and quadratic update at the end of each '
            'step, even when reporting the uncorrected amplitude.','',
            '| Limit dB | Quantity | Fastest t | Product | Step | Time s | MiB | Worst dB | Weak dB | Residual |',
            '|---:|:---|---:|:---|---:|---:|---:|---:|---:|---:|']
    for limit in [.1,.01,.001]:
        for key in ['raw','stationary']:
            available = [(s['elapsed_s'],r,s) for r in rows for s in r['steps']
                         if max(s[key]['worst_dB'],s[key]['weak_worst_dB'])<=limit]
            if available:
                wall,r,s = min(available,key=lambda v:v[0])
                out.append(f"| {limit:g} | {key} | {r['tolerance']:g} | {r['precision']} | {s['iteration']} | "
                           f"{wall:.3f} | {s['peak_MiB']:.1f} | {s[key]['worst_dB']:.4g} | "
                           f"{s[key]['weak_worst_dB']:.4g} | {s['largest_residual']:.3g} |")
            else:
                out.append(f"| {limit:g} | {key} | No pass | – | – | – | – | – | – | – |")
    out += ['','## Reproduce','',
            'Prepare the sector and original reaction from [RESPONSE](RESPONSE.md). '
            'The last command reads the committed measurements.','',
            '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4']
    for f in files:
        out.append('(')
        for r in read(f):
            out.append(f"  python -m checks.stationary {r['path']} {r['tolerance']:g} "
                       f"--corrections {r['corrections']} --precision {r['precision']} "
                       f"--reference {r['reference']} --batch {r['batch']} || exit")
        out.append(') >'+f)
    out += ['python -m checks.stationary_report '+' '.join(files),'~~~','']
    Path('results/STATIONARY.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='*',default=['results/stationary.jsonl'])
    write(p.parse_args().files)
