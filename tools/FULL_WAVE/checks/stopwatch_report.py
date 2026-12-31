"""Reproduce the measurements of cancellation polling intervals."""
from collections import defaultdict
from pathlib import Path
from statistics import median

from .compact_report import collect


def main():
    tests = defaultdict(list)
    for file in ('cancel_0','cancel_320000000','cancel_large','cancel_640000000'):
        for r in collect(file):
            tests[r['path'],r['work']].append(r)
    assert len(tests)==9
    text = ['# Cancellation inside range compression','',
            f"Linux x64, {r['cpu']}, four-core quota shared with other jobs. One worker "
            "and one BLAS thread. Use the physical impedance matrices in [STACKS.md](STACKS.md). "
            "Measure from just before entering the compression to return. The callback "
            "never requests an actual stop here. Record the longest interval between checks, "
            "including the time to the first check and after the last. Use the median time "
            "and median longest interval across repeats. Also include the maximum wall interval "
            "over any pass. Waiting on CPU scheduling affects all the wall times. These timings "
            "cannot bound interruption latency on a different system or in a different stage.",'',
            "After compressing each matrix, recompute its complete lifted relative Frobenius "
            "error in double precision on the first pass. The measured compression times exclude "
            "that check, file loading and construction of the common input. MiB is the largest "
            "process peak including those steps. The range tolerance is 1.5e−6. The original "
            "runs one full projection and update per iteration. The revised path limits each "
            "of these products to about 320 or 640 million complex multiply-adds per call and checks "
            "for a stop before each call.",'',
            '| GHz | Quarter | Path | Passes | Rank | Lifted error | MiB | CPU s | Wall s | Polls | Longest CPU s | Longest wall s | Max wall gap s |',
            '|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for (file,work),rows in sorted(tests.items()):
        size = 6 if 'stack6' in file else 4
        quarter = int(file[-5])
        label = f"{work//1000000} M" if work else 'Original'
        m = lambda k:median(v[k] for v in rows)
        peak = lambda k:max(v[k] for v in rows)
        assert all(r['lifted']<=r['tolerance'] and r['bound']<=r['tolerance'] for r in rows)
        text.append(f"| {size} | {quarter} | {label} | {len(rows)} | {m('rank')} | {peak('lifted'):.4g} | "
                    f"{peak('peak_MiB'):.1f} | {m('cpu_s'):.3f} | {m('wall_s'):.3f} | {m('callbacks')} | "
                    f"{m('max_cpu_s'):.3f} | {m('max_wall_s'):.3f} | {peak('max_wall_s'):.3f} |")
    text += ['', 'The last group uses only one pass per method. The purpose is to find '
             'periods without a cancellation check. Single-pass differences in elapsed '
             'time are especially sensitive to this machine’s other workloads. A unit test '
             'interrupts a projection between panels and checks both the computed prefix '
             'and untouched remainder. Use 640 M for the range projections. It took fewer CPU '
             'seconds than 320 M in these trials while keeping the longest measured CPU '
             'interval below 0.35 s on the largest stack. The largest stack still took more '
             'CPU time with either panel setting than without panels.', '',
             '## Reproduce','',
             'Use the checkout setup from ROCKET.md. The first two commands save the '
             'common input matrices. Skip them if those files already exist.', '',
             '```sh','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
             'python -m checks.stack_data',
             'python -m checks.stack_data --ghz 6 --tag stack6',
             'for work in 0 320000000; do',
             '  for path in scratch/stack-3.npz scratch/stack6-0.npz; do',
             '    python -m checks.stopwatch "$path" --work "$work" || exit 1',
             '  done >"results/cancel_$work.jsonl"','done',
             'for work in 0 320000000; do',
             '  python -m checks.stopwatch scratch/stack6-3.npz --work "$work" --cycles 1 || exit 1',
             'done >results/cancel_large.jsonl',
             'for path in scratch/stack-3.npz scratch/stack6-0.npz scratch/stack6-3.npz; do',
             '  cycles=3; if [ "$path" = "scratch/stack6-3.npz" ]; then cycles=1; fi',
             '  python -m checks.stopwatch "$path" --work 640000000 --cycles "$cycles" || exit 1',
             'done >results/cancel_640000000.jsonl',
             'python -m checks.stopwatch_report',
             'python -m unittest checks.test_blocked checks.test_hierarchy checks.test_symmetric checks.test_factor_store',
             '```','']
    Path("results/CANCEL.md").write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
