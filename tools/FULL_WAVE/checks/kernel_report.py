"""Generate the matched two-current strip experiment table."""
from pathlib import Path
from statistics import median
from .rocket_report import read


def main():
    data = read('results/kernel_standard.jsonl')+read('results/kernel_high.jsonl')
    [(os,cpu,threads,units)] = {(v['system'],v['cpu'],v['native_threads'],v['dof']) for v in data}
    with Path('results/MATERIAL_KERNEL.md').open('w',encoding='utf-8') as f:
        def line(s=''):
            print(s,file=f)
        line('# Two-current integration profile')
        line()
        line(f'{os.capitalize()} x64, {cpu}, {threads} thread. Compare fixed spatial strips on the '
             f'{units:,}-unknown survey discretization. Scale free-space frequency so all three media '
             'have the same magnitude of internal wavenumber. The coarse and fine quadrature tests use '
             'different strip widths. A stage changes neither the triangle mesh nor the quadrature order.')
        line()
        line('The baseline pairs real waves and uses scalar libm for complex propagation. '
             'The paired stage evaluates passive decay and its gradient in pairs. '
             'The affine stage additionally shares constant and linear terms across source edges. '
             'The error is the maximum relative Frobenius difference from the all-scalar strip. '
             'Peak MiB includes reference arrays and differencing. Time is the median assembly '
             'interval in alternating order. No other solver job was active.')
        line()
        line('| High order | Rows | Medium | Kernel | Repeats | s | MiB | Speedup | Relative error |')
        line('|:---|---:|:---|:---|---:|---:|---:|---:|---:|')
        for high in [False,True]:
            for material in ['air','coating','absorber']:
                for stage,label in enumerate(['baseline','paired','affine'],1):
                    a = [v for v in data if v['high']==high and v['kind']==material and v['stage']==stage]
                    seconds = median(r['assembly_s'] for r in a)
                    if stage==1:
                        base = seconds
                    peak = max(r['peak_MiB'] for r in a)
                    err = max(r['relative_frobenius'] for r in a)
                    line(f"| {'yes' if high else 'no'} | {a[0]['rows']} | {material} | {label} | {len(a)} | "
                         f"{seconds:.4f} | {peak:.1f} | {base/seconds:.3f}× | {err:.3g} |")
        line()
        line('The production setting keeps the original real-wave rule. In lossy media it uses the '
             'affine stage at standard order and the paired stage at high order. The additional '
             'affine work at high order had opposite effects in the two materials. '
             'For reproducibility set the thread limits to one and run')
        line()
        line('~~~text')
        line('python -m checks.kernel_pair --count 64 --repeats 4 > results/kernel_standard.jsonl')
        line('python -m checks.kernel_pair --high --count 28 --repeats 4 > results/kernel_high.jsonl')
        line('python -m checks.kernel_report')
        line('~~~')


if __name__=='__main__':
    main()
