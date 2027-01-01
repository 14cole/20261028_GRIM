"""Rescore every contribution of a retained symmetry sector, including rejected factors."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from .metrics import score
from .rocket_report import read


ROOT = Path('results')


def name(r):
    s = r['method']
    if s!='plain':
        s += f"-{r['tolerance']:g}"
    if s.split('-')[0] not in ('plain','prefix'):
        s += f"-{r['width']}"
    if r['promote']:
        s += '-double'
    return s+f"-r{r['trial']}"


def command(r):
    args = (f"{r['method']} --tolerance {r['tolerance']:g} --width {r['width']} "
            f"--hold {r['hold']} --seed {r['seed']} --trial {r['trial']}")
    return 'nice -n 19 python -m checks.nested_trial '+args+(' --promote' if r['promote'] else '')


def write(extra):
    files = ['nested_probe']+(['nested_retry'] if extra else [])
    rows = {tag:read(ROOT/(tag+'.jsonl')) for tag in files}
    all_runs = sum(rows.values(),[])
    assert len({name(r) for r in all_runs})==len(all_runs)
    assert [r['method'] for r in rows['nested_probe']]==['qr','real','id','lu','prefix','plain']
    assert all(r['threads']==1 and r['system']=='linux' and r['input']=='scratch/tree4.npz' for r in all_runs)
    cpu, = {r['cpu'] for r in all_runs}
    n, = {r['n'] for r in all_runs}
    cols, = {r['columns'] for r in all_runs}
    lines = ['# Eliminate interior combinations before joining siblings','',
        f'Reload the [same 4 GHz 100 inch impedance sector](TREES.md), {n:,} weighted '
        f'currents and {cols} incident columns. This is one sector of a monostatic calculation. '
        'Compare each contribution xᵀw with the fully factored control. These dB values test the '
        'algebra on a fixed operator. The RCS of the whole target requires the sum of its sectors.','',
        f'Linux x64 on {cpu} with a four-core quota. Use a fresh low-priority process with one '
        'BLAS worker and other simultaneous jobs. Factor includes sample construction. '
        'Substitution includes corrections. Total is their sum, CPU is process time in the same '
        'interval. Peak MiB is RSS through solve and through audit. Exclude archive reading and '
        'the independent evaluation of the full matrix in complex double precision from the timed '
        'interval. Use wall and CPU time together because of variable contention.','',
        'Plain uses the production reciprocal factor. Prefix drops low-energy rows of existing '
        'strip factors for the inverse and retains the complete operator for corrections. '
        'The remaining methods use [nested elimination](../checks/nested_inverse.py). '
        'QR selects rows by column pivoting on the ordinary transpose of a complex sketch. '
        'Real puts the real and imaginary parts side by side, ID uses SciPy’s deterministic '
        'interpolative decomposition, and LU chooses rows from partial pivots. '
        'Gram forms the real row Gram matrix of the real representation and uses a fully pivoted '
        'Cholesky decomposition. This squares the condition number. Use double precision for '
        'that matrix below tolerance 0.002. A second independent sketch screens the interpolation before any elimination. '
        'Report failures with their actual fields when the iteration remained finite.','',
        '| Method | Factor s | Solve s | Total s | CPU s | Peak MiB | Audit MiB | Factors MB | Full residual | Sketch defect | Accepted |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|']
    errors,work,reject = [],[],[]
    baseline = None
    with (ROOT/'nested_errors.csv').open('w',newline='',encoding='ascii') as stream:
        w = csv.writer(stream,lineterminator='\n')
        w.writerow(['method','accepted','column','weak','signed_dB','absolute_m'])
        for r in all_runs:
            test = name(r)
            if r['case']=='refused':
                reject.append(f"* {test} after {r['wall']:.3f} s and {r['cpu_s']:.3f} CPU s "
                              f"at {r['peak_MiB']:.1f} MiB, {r['reason']}")
                continue
            assert r['case']=='nested'
            z,y = [np.array(r[k],float).view(complex) for k in ('values','control')]
            assert z.shape==y.shape==(cols,)
            if baseline is None:
                baseline = y
            np.testing.assert_array_equal(baseline,y)
            check = score(z,y)
            for k,v in check.items():
                np.testing.assert_allclose(r[k],v,rtol=1.e-10,atol=1.e-12)
            accept = r['converged'] and r['full_residual']<2.e-4 and r['independent_defect']<2.e-4
            lines.append(f"| {test} | {r['factor_s']:.3f} | {r['solve_s']:.3f} | {r['wall']:.3f} | "
                         f"{r['cpu_s']:.3f} | {r['peak_solve_MiB']:.1f} | {r['peak_MiB']:.1f} | "
                         f"{r['factor_bytes']/1.e6:.3f} | {r['full_residual']:.4g} | "
                         f"{r['independent_defect']:.4g} | {accept} |")
            peak = abs(y).max()
            db = 20.*np.log10(np.maximum(abs(z)/peak,1.e-15)/np.maximum(abs(y)/peak,1.e-15))
            for i,d in enumerate(db):
                w.writerow([test,int(accept),i,int(abs(y[i])<peak*.01),d,abs(z[i]-y[i])])
            errors.append(f"| {test} | {r['above_floor']} | {r['pct_1dB']:.3f}% | {r['over_3dB']} | "
                          f"{r['worst_dB']:.6g} | {cols-r['above_floor']} | {r['weak_over_3dB']} | "
                          f"{r['weak_worst_dB']:.6g} | {r['relative_complex_peak']:.5g} | "
                          f"{r['current_change']:.5g} |")
            log = r['log']
            if 'nodes' in log:
                skip = sum('skip' in v for v in log['nodes'])
                work.append(f"| {test} | {log['largest']} | {skip} | {log['sample']:.3f} | "
                            f"{log['front']:.3f} | {log['interpolate']:.3f} | {log['eliminate']:.3f} | "
                            f"{len(log['residuals'])} | {log['residuals'][0]['relative']:.4g} | "
                            f"{log['residuals'][-1]['relative']:.4g} |")
    lines.extend(['','Acceptance requires the final full-precision replay and the independent signed '
        'sketch defect below 2e−4. The relaxed inverses must also achieve a relative residual '
        'of 2e−6 against the retained single-precision operator in at most five substitutions. '
        'A false entry excludes that time from speed comparisons at equal accuracy. '
        'The [column errors](nested_errors.csv) include the weak terms below −40 dB relative '
        'to the peak contribution. Δx is the worst relative current change in a column.','',
        '| Method | Through | ≤1 | >3 | Worst dB | Weak | >3 | Weak dB | ΔF / peak | Δx |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*errors,'',
        '## Nested work','',
        'Largest counts the maximum current indices in a local elimination. Skip counts '
        'interpolation attempts that failed screening or exhausted their training rank. '
        'Both keep the original indices. Stage times are wall seconds.','',
        '| Method | Largest | Skip | Samples | Front | Select | Eliminate | Products | Initial | Final |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*work])
    if reject:
        lines.extend(['','## Stopped before an answer','',*reject])
    lines.extend(['','## Reproduce','',
        'Freeze the sector and create the current control as in [TREES](TREES.md) through '
        'the first `checks.tree_replay` command. Then run','',
        '~~~sh','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'python -m unittest checks.test_nested_inverse'])
    for tag,part in rows.items():
        lines.extend(['(',*['  '+command(r)+' || exit' for r in part],f') >results/{tag}.jsonl'])
    lines += ['python -m checks.nested_report'+(' --extra' if extra else ''),'~~~','']
    (ROOT/'NESTED.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--extra',action='store_true')
    write(p.parse_args().extra)
