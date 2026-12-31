"""Relative timings of the CPU-dispatched far-panel kernels."""
from pathlib import Path
from statistics import median
from .rocket_report import read


def main():
    runs = ['wide_pilot','wide_real']
    with Path('results/WIDE.md').open('w',encoding='utf-8') as out:
        def line(t=''):
            print(t,file=out)
        line('# Source-panel SIMD')
        line()
        line('Compare the same real-medium operator strips with the scalar double-precision '
             'quadrature. Each pair uses the original three-point rules. Two lanes process '
             'abscissae in a single pair. Four or eight lanes process separate source triangles. '
             'The wider implementations require AVX2 with FMA or AVX-512F with FMA and operating '
             'system register support. Unsupported machines automatically fall back. Peak memory '
             'includes scalar controls, all prior tests in the same process and Python. Times '
             'are medians of repeated strip assembly, excluding mesh generation and scoring. '
             'Each row takes the largest relative Frobenius error across repetitions.')
        for filename,heading in zip(runs,('Pilot with overlapping multithreaded work','Larger repeat')):
            rows = read(f'results/{filename}.jsonl')
            line()
            line('## '+heading)
            line()
            r = rows[0]
            line(f"{r['system'].capitalize()} x64, {r['cpu']}, {r['threads']} BLAS thread, "
                 f"{r['native_threads']} native thread, {r['ghz']} GHz. The larger repeat overlapped "
                 "a separate single-thread volume check. The first mesh setup also overlapped the last plate.")
            line()
            line('| Test | Rows | Width | Lanes | Repeats | Wall s | CPU s | MiB | Wall speedup | Relative error |')
            line('|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
            for kind in dict.fromkeys(r['kind'] for r in rows):
                bench = [r for r in rows if r['kind']==kind]
                base = median(r['assembly_s'] for r in bench if r['lanes']==2)
                for lanes in sorted(set(r['lanes'] for r in bench)):
                    data = [r for r in bench if r['lanes']==lanes]
                    first = data[0]
                    wall = median(r['assembly_s'] for r in data)
                    cpu = median(r['process_s'] for r in data)
                    high = max(r['peak_MiB'] for r in data)
                    err = max(r['relative_frobenius'] for r in data)
                    line(f"| {kind} | {first['rows']} | {first['dof']} | {lanes} | {len(data)} | "
                         f"{wall:.5f} | {cpu:.5f} | {high:.1f} | {base/wall:.3f}× | {err:.3g} |")
        line()
        line('PEC uses the combined field. EFIE uses the same mesh with zero magnetic share. Dual '
             'tests both electric and magnetic currents. The published solver selects the widest '
             'supported width for real far pairs at standard order. See [the lossy tests](DAMPED.md) '
             'for the subsequent extension to complex media. This benchmark measures matrix entries only.')
        line()
        line('## Reproduce in tools/FULL_WAVE')
        line()
        line('```bash')
        line('export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1')
        line('python -m checks.wide --ghz 1.5 --rows 48 --repeats 3 > results/wide_pilot.jsonl')
        line('python -m checks.wide --ghz 3 --rows 80 --repeats 5 --kinds efie pec dual > results/wide_real.jsonl')
        line('python -m checks.wide_report')
        line('```')


if __name__=='__main__':
    main()
