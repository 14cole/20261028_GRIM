"""Compare near-only compression with its effects on the final coupling."""
from argparse import ArgumentParser
from pathlib import Path
from .rocket_report import read


def write(files):
    data = [r for f in files for r in read(f)]
    ok = [r for r in data if r['case']=='band_chain']
    ref = {r['ghz']:r for r in ok if r['variant']=='current'}
    rows = [r for g in sorted(ref) for r in ok if r['ghz']==g]
    assert all(r['threads']==4 and r['cpu']==rows[0]['cpu'] for r in rows)
    lines = ['# Spatial bands through a join and substitution','',
             f"Linux x64, {rows[0]['cpu']}, four-core quota, four native and BLAS threads. "
             'Each run uses a fresh process. The [bands study](BANDS.md) measured the '
             'compression of one quarter of an upper off-diagonal block on the loaded '
             'rocket. Here all four quarters are included, as are the subsequent merge, '
             f"a symmetric factorization and {rows[0]['columns']} independent complex "
             'right-hand sides. Each quarter is a stack of already compressed physical '
             'strips. The test omits fresh integration and folding during the comparisons. '
             'Use relative Frobenius norms.','',
             'The off-diagonal data come from the actual surface equations. The two child '
             'diagonals are scaled identities, each with scalar 1.5 times the Frobenius '
             'norm of the off-diagonal block. This keeps the system well conditioned and '
             'isolates the join, including its dependence on rank. Real child factors '
             'would add solve and paging costs. No RCS error can be inferred from this test.','',
             '## Building the common data','',
             'The two middle quarters use four threads. Earlier [outer quarters](STACKS.md) '
             'used one. Stored MB is the total compressed strip size. Seconds measure the '
             'quarter, including verification against its directly integrated block. The '
             'process peak includes mesh setup and previous quarters.','',
             '| GHz | Quarter | Rows | Width | Stacked rows | Stored MB | Threads | Wall s | MiB | Error |',
             '|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for g in sorted(ref):
        src = read('results/stack_data'+('' if g==4 else '6')+'.jsonl')
        for r in sorted(src+read(f'results/band_middle{g}.jsonl'),key=lambda t:t['quarter']):
            assert r['cpu']==rows[0]['cpu']
            lines.append(f"| {g} | {r['quarter']} | {sum(r['heights']):,} | {r['width']:,} | "
                         f"{sum(r['ranks']):,} | {r['stored_bytes']/1e6:.2f} | {r['threads']} | "
                         f"{r['section_s']:.2f} | {r['peak_MiB']:.1f} | {r['relative']:.3g} |")
    lines.extend(['','## Same physical inputs','',
              'Change the last quarter (near), the final merge (parent) or both. '
              'Try the same relative thresholds, 1.5e−6 per quarter and 4.5e−6 for '
              'the parent. Rank is the number of columns passed to the next stage. '
              'If range finding fails, a block diagonal basis can retain more columns. '
              'Timing columns give wall seconds. Total and CPU seconds include all four '
              'quarter merges, the parent, factorization and solution. Exclude reading '
              'the common data, forming the known right sides and scoring. Peak MiB '
              'includes verification and the retained original inputs.','',
              '| GHz | Method | Where | Near rank | Parent rank | Near s | Parent s | Join s | Solve s | Total s | CPU s | Factor MB | MiB | Block error | Solve error |',
              '|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for r in rows:
        c,p = r['children'][-1],r['parent']
        lines.append(f"| {r['ghz']} | {r['variant']} | {r['scope'] if r['variant']!='current' else '–'} | "
                     f"{c['rank']:,} | {p['rank']:,} | {c['wall_s']:.3f} | {p['wall_s']:.3f} | "
                     f"{r['join_s']:.3f} | {r['solve_s']:.3f} | {r['wall_s']:.3f} | {r['cpu_s']:.3f} | "
                     f"{r['factor_bytes']/1e6:.2f} | {r['peak_MiB']:.1f} | {r['lifted']:.3g} | "
                     f"{r['solve_error']:.3g} |")
    lines.extend(['','Reconstruct the entire parent and every input strip in double precision. '
                  'Block error compares these physical rectangles after applying the original '
                  'left factors. The table above it measures the initial strip error separately. '
                  'Form the right sides from independent complex Gaussian solutions and the '
                  'input strips in double. Cast the right sides to complex single precision. '
                  'Solve error is the maximum relative 2-norm difference over all solutions.',''])
    for r in data:
        if r['case']=='refused':
            lines.append(f"* {r['ghz']} GHz {r['variant']} {r['scope']} refused after {r['seconds']:.3f} s "
                         f"at {r['peak_MiB']:.1f} MiB. {r['reason']}")
    lines.extend(['','## Reproduce from tools/FULL_WAVE','',
                  'Generate the two outer quarters at each frequency as in [BANDS.md](BANDS.md).','',
                  '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4'])
    for g in sorted(ref):
        tag = 'stack' if g==4 else 'stack6'
        lines.append(f'python -m checks.stack_data --threads 4 --ghz {g} --tag {tag} --quarters 1 2 >results/band_middle{g}.jsonl')
    for file in files:
        lines.append('(')
        for r in read(file):
            lines.append(f"  python -m checks.band_chain {r['ghz']} {r['variant']} --scope {r['scope']} --count {r['columns']} || exit")
        lines.append(') >'+file)
    lines.extend(['python -m checks.chain_report '+' '.join(files),'~~~',''])
    Path('results/CHAIN.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    write(**vars(p.parse_args()))
