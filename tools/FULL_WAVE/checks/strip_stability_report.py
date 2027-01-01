"""Compare unshortened factors and cost-based prefixes on physical strips."""
from pathlib import Path
from statistics import median

from .rocket_report import read
from .strip_stability import METHODS

ROOT = Path('results')


def report():
    trials = read(ROOT/'strip_stability.jsonl')
    profiles = read(ROOT/'strip_profile.jsonl')
    cpu = trials[0]['cpu']
    assert all(r['cpu']==cpu and r['threads']==1 and r['system']=='linux' for r in trials)
    lines = ['# Stability of successive range projections','',
        f'Linux x64 on {cpu}. One low-priority worker and one BLAS thread '
        'sharing a four-core quota. Use the same complex single-precision inputs '
        'as the [physical strip experiment](STRIPS.md), in one process. These '
        'CPU and wall times include rejected searches, excluding independent '
        'double checks. Use the sum of per-panel medians from forward and reverse '
        'order. The peak RSS through a search includes earlier tests in the same process.','',
        'Each method projects the complete residual in every pass. Ordinary uses '
        'the default. Adaptive varies the batch using the observed residual decay. '
        'Polish factors the complete returned left basis again by QR and moves '
        'the triangular factor to the right. Once projects a new sketch away from '
        'the previous blocks. Twice repeats after an intervening QR. Rotate uses '
        'a complex double Gram matrix of each new right block to reorder that '
        'block in decreasing singular value. Joint combines Twice and Rotate.','',
        'For each branch sample four expensive strips. Count a dense return at '
        'full storage with zero approximation error and no shortened prefix. '
        'Report the largest complete relative Frobenius error, the largest '
        'ratio of that error to the local tolerance, and the largest '
        '‖QᴴQ − I‖F / √rank. The prefix uses the cost rule for an inverse with '
        'tolerance 0.03, separately from the operator. Compare each prefix product '
        'to the original input before any compression. The last column gives the '
        'largest absolute difference between that measured relative error and '
        'the discarded right-factor norm divided by the input norm. '
        'This is a heuristic for building a preconditioner. Only a residual '
        'against the saved operator tests that preconditioner in a solve.','',
        '| Surface | Branch | Method | Dense / trials | Wall s | CPU s | MiB | MB | Error | Ratio | Gram | Prefix error | Estimate gap |',
        '|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    counted = 0
    for prof in profiles:
        label = 'skin' if prof['model'] else 'metal'
        for stage in ('exact','folded'):
            data = [r for r in trials if r['archive']==prof['archive'] and r['stage']==stage]
            panels = sorted(set(r['panel'] for r in data))
            assert len(panels)==4
            for method in METHODS:
                rows = [r for r in data if r['variant']==method]
                assert len(rows)==len(panels)*2
                assert all(r['bound']<=r['tolerance'] and r['short_rank']<=r['rank'] for r in rows)
                counted += len(rows)
                def total(key):
                    return sum(median(r[key] for r in rows if r['panel']==p) for p in panels)
                def largest(key):
                    return max(r[key] for r in rows)
                ratio = max(r['error']/r['tolerance'] for r in rows)
                delta = max(abs(r['short_error']-r['short_bound']) for r in rows)
                dense = sum(r['rank']==0 for r in rows)
                lines.append(f"| {label} | {stage} | {method} | {dense} / {len(rows)} | "
                             f"{total('wall_s'):.4f} | {total('cpu_s'):.4f} | "
                             f"{largest('peak_during_MiB'):.1f} | {total('storage')/1.e6:.3f} | "
                             f"{largest('error'):.4g} | {ratio:.4g} | {largest('orth'):.4g} | "
                             f"{largest('short_error'):.5g} | {delta:.4g} |")
    assert counted==len(trials)
    lines += ['','## Reproduce from tools/FULL_WAVE','',
        'Run the two profiling commands with `--save-panels` in [STRIPS](STRIPS.md) first. '
        'The panel ranking uses elapsed process CPU, so the exact selection may change. '
        'The [raw trials](strip_stability.jsonl) identify the measured positions.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'nice -n 19 python -m checks.strip_stability >results/strip_stability.jsonl',
        'python -m checks.strip_stability_report','~~~','']
    (ROOT/'STRIP_STABILITY.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    report()
