"""Build the live factor comparison. Each JSON record is a separate process."""
from pathlib import Path
import sys
from .rocket_report import read


def report(files):
    runs = {Path(f).stem.removeprefix('factor_'):read(f) for f in files}
    platforms = {(r['cpu'],r['system'],r['threads']) for rows in runs.values() for r in rows}
    if len(platforms)!=1:
        raise ValueError('Use a common CPU and thread count')
    cpu,platform,threads = platforms.pop()
    with Path('results/FACTORS.md').open('w',encoding='utf-8') as out:
        def line(t=''):
            print(t,file=out)
        def mib(x):
            return f'{x/2**20:.2f}'
        line('# Bounds on live factor storage')
        line()
        line(f'{platform.capitalize()} x64 on {cpu}, {threads} thread. Each solve is a separate process. '
             'These tests shared the CPU with the longer 10 GHz sweep. Use the times to interpret the '
             'cost of data movement with caution. The process high-water mark includes Python and the '
             'synthetic test. Only the factorization phase has a reduced allowance. The assembly and '
             'substitution budgets in the application include additional workspace estimates.')
        line()
        line('The matrix is diagonal plus a fixed-seed complex perturbation of rank 48. Its size is 4096. '
             'The right-hand sides are constructed from 48 independent, known solutions. General and '
             'reciprocal matrices use distinct products. Test every column against those solutions and '
             'apply the original matrix to each answer. Residual and solution error are the maximum relative '
             'Euclidean errors across columns. No radar fields enter this algebra test. Failed rows give '
             'elapsed time up to the refusal. File peak is separate from total transfers.')
        line()
        line('| Version | Symmetric | Cap MiB | s | Process MiB | Factor work MiB | File MiB | Reused MiB | Read MiB | Residual | Solution error |')
        line('|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
        for label,rows in runs.items():
            for r in rows:
                first = f"| {label} | {'yes' if r['symmetric'] else 'no'} | {r['budget_MiB']:g} | {r['seconds']:.3f} | {r['peak_MiB']:.1f} | "
                io = r['scratch']
                rest = f"{mib(io['peak_bytes'])} | {mib(io['reused_bytes'])} | {mib(io['read_bytes'])}"
                if 'reason' in r:
                    line(first+f'– | {rest} | refused | – |')
                else:
                    if io['live_bytes'] or r['live'] or r['high']['factorization']>r['budget_MiB']*2**20:
                        raise ValueError('Incomplete release or exceeded factor cap')
                    line(first+f"{mib(r['high']['factorization'])} | {rest} | {r['residual']:.4g} | {r['solution_error']:.4g} |")
        line()
        line('## Reproduce in tools/FULL_WAVE')
        line()
        line('Use the same checks/factor_budget.py for every version. For before, copy the harness '
             'into a separate checkout with the implementation at f1e3122. For after, use bed7653, '
             'where completed subfactors can move to disk. Deferred also lets parent matrices move '
             'while their children are factored. Use the indicated implementation for each run, then '
             'regenerate the table with all JSON lines files present.')
        line()
        line('```bash')
        line('export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1')
        line("for s in '' --symmetric; do for n in 100 16 8; do")
        line('    python -m checks.factor_budget $s --mib "$n"')
        line('done; done > results/factor_VERSION.jsonl')
        line('python -m checks.factor_report '+' '.join(files))
        line('```')


if __name__=='__main__':
    report(sys.argv[1:] or ['results/factor_before.jsonl','results/factor_after.jsonl',
                            'results/factor_deferred.jsonl'])
