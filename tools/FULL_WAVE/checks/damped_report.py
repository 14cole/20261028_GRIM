"""Damped and lossless strip integrals on the same pairs and geometry."""
from pathlib import Path
from statistics import median
from .rocket_report import read


def main():
    series = [('pilot','Small strip during a larger solve'),
              ('3','Larger strip during a larger solve'),
              ('isolated','Larger strip with no competing solver')]
    samples = [(s,title,read(f'results/damped_{s}.jsonl')) for s,title in series
               if Path(f'results/damped_{s}.jsonl').is_file()]
    commands = []
    with Path('results/DAMPED.md').open('w',encoding='utf-8') as out:
        def line(t=''):
            print(t,file=out)
        line('# Parallel evaluation of damped waves')
        line()
        line('Compare full two-current matrix strips with the scalar double-precision operator. '
             'The mesh frequency sets the survey triangulation of the finned body. Rescale the '
             'carrier in each medium to keep |k| fixed. The coating uses relative permittivity '
             '2.72 − 0.08j and permeability 1.15 − 0.02j. The absorber uses 17 − 0.353j and '
             '3.33 − 1.72j. All kernels use the same quadrature. Two lanes process pairs of '
             'sample points. Four and eight lanes process separate well-separated sources. '
             'The fallback and all near pairs use portable instructions.')
        line()
        line('The order reverses after every repetition. Times are medians for assembly alone. '
             'Peak MiB includes Python, the control, differencing and preceding rows in each '
             'process. Report the maximum relative Frobenius error and maximum entry error '
             'divided by the largest control entry. The concurrent runs were at reduced priority '
             'under a four-core quota. Both scheduling delays and cache contention affect them. '
             'The CPU time ratio divides the paired median by that of the indicated width. '
             'The results describe assembly only.')
        for tag,title,rows in samples:
            r = rows[0]
            line()
            line('## '+title)
            line()
            line(f"{r['system'].capitalize()} x64, {r['cpu']}, {r['threads']} BLAS thread, "
                 f"{r['native_threads']} native thread. Mesh at {r['mesh_ghz']:g} GHz. "
                 f"{r['rows']:,} rows of width {r['dof']:,}.")
            line()
            line('| Medium | Lanes | Repeats | Wall s | CPU s | MiB | CPU ratio | Frobenius | Entry / peak |')
            line('|:---|---:|---:|---:|---:|---:|---:|---:|---:|')
            for kind in dict.fromkeys(r['kind'] for r in rows):
                bench = [r for r in rows if r['kind']==kind]
                base = median(r['process_s'] for r in bench if r['stage']==3)
                for stage in (3,4,5):
                    data = [r for r in bench if r['stage']==stage]
                    lanes = min(data[0]['supported'],2**(stage-2))
                    cpu = median(r['process_s'] for r in data)
                    wall = median(r['assembly_s'] for r in data)
                    high = max(r['peak_MiB'] for r in data)
                    err = max(r['relative_frobenius'] for r in data)
                    peak = max(r['relative_peak'] for r in data)
                    line(f'| {kind} | {lanes} | {len(data)} | {wall:.5f} | {cpu:.5f} | '
                         f'{high:.1f} | {base/cpu:.3f}× | {err:.3g} | {peak:.3g} |')
            cmd = '' if tag=='isolated' else 'nice -n 15 '
            commands.append(cmd+f"python -m checks.kernel_pair --ghz {r['mesh_ghz']:g} "
                            f"--count {r['rows']//2} --repeats {len(data)} --stages 3 4 5 "
                            f">results/damped_{tag}.jsonl")
        line()
        line('Use the widest supported path for standard-order far pairs. Keep the paired '
             'path for unsupported processors. The first pilot alone was inconclusive. '
             'Simultaneous solver load varied strongly during the second comparison as well. '
             'These matrix errors measure agreement with the scalar code, independent of '
             'surface discretization error.')
        line()
        line('## Reproduce in tools/FULL_WAVE')
        line()
        line('```bash')
        line('export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1')
        for cmd in commands:
            line(cmd)
        line('python -m checks.damped_report')
        line('python -m unittest checks.test_wide checks.test_material_kernel checks.test_dual')
        line('```')


if __name__=='__main__':
    main()
