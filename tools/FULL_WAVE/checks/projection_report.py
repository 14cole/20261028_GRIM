"""Summarize projection kernels on two orderings of the same physical data."""
from pathlib import Path
from statistics import median
from .compact_report import collect


def main():
    before = collect('projection_trial')
    after = collect('projection_after')
    repeat = collect('projection_repeat')
    final = collect('projection_final')
    first = before[0]
    text = ['# Projecting physical rows into symmetry sectors','',
        f"Linux x64, {first['cpu']}, one thread. These low-priority processes shared a "
        "four-core host with a large sweep and meridian checks. The CPU column reduces "
        "the effect of scheduling delays. Clocks start after assembling the common input "
        "and allocating the common destination buffers. Preparatory work on the maps is "
        "timed. MiB is peak process RSS for the run, including the control, input and results.",'',
        f"Use {first['shape'][0]} physical rows of the {first['ghz']:g} GHz assembly rocket "
        f"on the survey mesh with {first['shape'][1]} source columns. Each trial projects "
        f"them through {first['projections']} signed maps into all sectors, with permuted "
        "and signed output rows. A natural column order comes from assembly. The axial "
        "order groups columns around their common orbit representative. Compare every "
        "complex entry against a SciPy sparse multiply. The operation order of the six "
        "methods is shuffled in each cycle.",'',
        'Original branches on the sign. Signed flips the high bits of the pair of doubles. '
        'Forward packs active signed input indices. Grouped gathers inputs in order by '
        'destination. Unroll also specializes four and eight terms. Production calls the '
        'solver including its shape and sign checks. In Trial it used the original '
        'kernel. In Group and Repeat it chose signed or unroll according to clustering '
        'and row count. In Final it uses forward for large unclustered inputs. '
        'All kernels preserve summation order. The initial meridian check finished '
        'before Repeat and Final. The large impedance sweep was active throughout.','',
        '| Run | Layout | Method | Cycles | Median s | Median CPU s | MiB | Max absolute |',
        '|:---|:---|:---|---:|---:|---:|---:|---:|']
    for title,rows,count in [('Trial',before,4),('Group',after,7),('Repeat',repeat,9),('Final',final,9)]:
        for layout in ('natural','axial'):
            data = [r for r in rows if r['layout']==layout]
            for name in ('original','signed','forward','grouped','unroll','production'):
                values = [r for r in data if r['method']==name]
                if not values:
                    continue
                assert len(values)==count
                assert all(r['shape']==first['shape'] and r['threads']==1 for r in values)
                text.append(f"| {title} | {layout} | {name} | {len(values)} "
                            f"| {median(r['wall_s'] for r in values):.4f} "
                            f"| {median(r['cpu_s'] for r in values):.4f} "
                            f"| {max(r['peak_MiB'] for r in values):.1f} "
                            f"| {max(r['max_abs'] for r in values):.4g} |")
    text.extend(['','## Repeat','',
        'With Zig 0.13.0 on PATH, run in tools/FULL_WAVE. The first measurement '
        'used the solver at 6ee9a12 with the new benchmark files. On later revisions '
        'use the original mode to reproduce the earlier calculation.', '',
        '```sh',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
        'python -m checks.projection_trial > results/projection_trial.jsonl',
        'python -m checks.projection_trial --modes 0 5 --cycles 7 > results/projection_after.jsonl',
        'python -m checks.projection_trial --modes 0 1 2 4 5 --cycles 9 > results/projection_repeat.jsonl',
        'python -m checks.projection_trial --modes 0 5 --cycles 9 > results/projection_final.jsonl',
        'python -m checks.projection_report','```',''])
    Path('results/PROJECTIONS.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
