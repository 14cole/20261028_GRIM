"""Compare compression of the same projected Maxwell strips."""
from pathlib import Path
from .rocket_report import read


def main():
    data = read('results/fold_pilot.jsonl')
    with Path('results/FOLD.md').open('w',encoding='utf-8') as out:
        def line(s=''):
            print(s,file=out)
        r = data[0]
        line('# Compression after symmetry projection')
        line()
        line(f"{r['system'].capitalize()} x64, {r['cpu']}, {r['threads']} thread, concurrent with the "
             "large sweep. Test the first physical row group against the far half of the scaled rocket. "
             "The loaded target has 100 + 15j ohms. Each case ran in one process. Times sum the extra "
             "compression in its five symmetry matrices. Exclude setup, original kernel assembly, the "
             "common sector projection and error scoring. Peak memory includes this common work. "
             "The ratio compares combined bytes for the two factors against the original interpolated "
             "representation. Errors use the full complex projected panels before and after compression. "
             "These local savings apply only where an axial interpolant was accepted.")
        line()
        line('| Skin | GHz | Rank before projection | Method | Wall s | CPU s | MiB | Retained | Worst relative Frobenius |')
        line('|:---|---:|---:|:---|---:|---:|---:|---:|---:|')
        for r in data:
            if r['case']!='training':
                continue
            for label in ('sketch','full','sample'):
                g = [v for v in data if v.get('method')==label and v['kind']==r['kind'] and v['ghz']==r['ghz']]
                if len(g)!=5 or any(v['case']!='recompression' for v in g):
                    raise ValueError('Missing a projected sector')
                def total(k):
                    return sum(v[k] for v in g)
                line(f"| {r['kind']} | {r['ghz']:g} | {r['maximum_rank']} | {label} | "
                     f"{total('recompress_s'):.4f} | {total('cpu_s'):.4f} | {max(v['peak_MiB'] for v in g):.1f} | "
                     f"{100*total('final')/total('original'):.2f}% | {max(v['relative'] for v in g):.4g} |")
        line()
        line('Sketch uses repeated signed projections and a full residual test with target 4e−6. '
             'Full diagonalizes the covariance of all columns. Sample uses twice as many random '
             'columns as the number of rows. The sampled candidate exceeded the target on one block. '
             'The full eigensolve saved some additional space at higher CPU cost. Use the first '
             'method in the solver and retain the original if the attempt fails.')
        line()
        line('```bash')
        line('export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1')
        line('for kind in pec loaded; do for g in 3 4; do')
        line('    python -m checks.fold_cost --ghz "$g" --kind "$kind" --leaf 2048')
        line('done; done > results/fold_pilot.jsonl')
        line('python -m checks.fold_report')
        line('```')


if __name__=='__main__':
    main()
