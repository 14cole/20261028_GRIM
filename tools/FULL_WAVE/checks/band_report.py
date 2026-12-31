"""Summarize the price in rank of reducing work on an ordered strip."""
from pathlib import Path
from .rocket_report import read
from .bands import CASES


def main():
    stems = ('bands4','bands4b','bands4svd','bands6')
    samples = {name:read('results/'+name+'.jsonl') for name in stems}
    first = samples[stems[0]][0]
    info = {r['path']:r for name in ('stack_data','stack_data6') for r in read(f'results/{name}.jsonl')}
    out = ['# Recompressing spatially ordered columns','',
           f"{first['system'].capitalize()} x64, {first['cpu']}, {first['threads']} worker and BLAS "
           "thread under a four-core quota. These low-priority runs overlap the 10 GHz impedance "
           "sweep. Each variant ran once on each listed problem. Use CPU times to judge the amount "
           "of computation and treat small differences as noise. Wall seconds cover compression. "
           "Peak MiB includes input, output, double-precision verification and earlier tests in the process.",'',
           "Use the difficult last quarter of each [frozen matrix](STACKS.md). The blocks are "
           "adjacent on the 100 inch rocket with a 100 + 15j ohm surface. The columns nearest "
           "the row domain come first. Split at the listed fractions, then work from the distant "
           "end toward these columns. At each pass approximate a band by randomized projection, "
           "then project the closer columns onto the same basis. Carry just their residual to "
           "the next pass. A basis introduced later is zero on earlier bands in the right factor. "
           "The norm variant orthogonalizes the new basis before reuse. The svd variants compute "
           "a thin SVD for the last band. Current tries the checked interpolant before the original "
           "blocked range finder.",'',
           "Give each of b bands a local absolute tolerance of 1.5e−6 times the starting "
           "Frobenius norm divided by √b. The local residual calculation omits rounding in "
           "applying the projections. Recompute the complete product in double, both directly "
           "and after lifting it with the original left factors. Both error columns are relative "
           "Frobenius norms. A dash means rank or error acceptance failed. There is no RCS "
           "comparison at this stage.",'',
           '| GHz | Variant | Cuts from near end | Batch | Rank | CPU s | Wall s | MiB | Relative | Lifted |',
           '|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|']
    commands = []
    for stem,rows in samples.items():
        for r in rows:
            assert r['cpu']==first['cpu'] and r['threads']==1 and r['tolerance']==1.5e-6
            trial = info[r['path']]
            assert trial['quarter']==3
            cuts = ', '.join(f'{v:g}' for v in CASES.get(r['variant'],())) or '–'
            err = f"{r['relative']:.4g} | {r['lifted']:.4g}" if r['success'] else '– | –'
            out.append(f"| {trial['ghz']:g} | {r['variant']} | {cuts} | {r['batch']} | "
                       f"{r.get('rank','–')} | {r['cpu_s']:.4f} | {r['wall_s']:.4f} | "
                       f"{r['peak_MiB']:.1f} | {err} |")
        commands.append(f"nice -n 15 python -m checks.bands {r['path']} --methods "+
                        ' '.join(d['variant'] for d in rows)+f" --batch {r['batch']} >results/{stem}.jsonl")
    out.extend(['','Keep the existing method for the production factors. Early termination of '
               "the distant part saves substantial processing time in some trials. It also "
               "increases the dimension of the correction at each join, which increases solve "
               "work and factor storage. The SVD can reduce that increase but absorbs much of "
               "the local saving. These are single-block measurements. They do not establish "
               "a faster complete sweep.",'',
               '## Reproduce from tools/FULL_WAVE','',
               '```bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
               'nice -n 15 python -m checks.stack_data >results/stack_data.jsonl',
               'nice -n 15 python -m checks.stack_data --ghz 6 --tag stack6 >results/stack_data6.jsonl',
               *commands,'python -m checks.band_report','```',''])
    Path('results/BANDS.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    main()
