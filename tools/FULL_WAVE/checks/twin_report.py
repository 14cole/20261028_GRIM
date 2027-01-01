"""Compare every stored sector after reducing two-current rectangles."""
from argparse import ArgumentParser
from itertools import groupby
from pathlib import Path
from .rocket_report import read
from .twin_trial import METHODS


def write(filenames):
    rows = [r for name in filenames for r in read(name)]
    cpu, = {r['cpu'] for r in rows}
    workers, = {r['threads'] for r in rows}
    assert all(r['case']=='twin' and r['system']=='linux' and r['options']['threads']==workers for r in rows)
    intro = [
        '# Reusing a test on the other current','',
        f'Linux x64 on {cpu}, shared four-core quota, {workers} native and BLAS workers. '
        'Use the 100 inch impedance body at 100 + 15j Ω with the earlier survey mesh ordering. '
        'The trial covers assembly and projection before compression. Each group uses '
        'a single process, starts with the current version and reverses the order in '
        'alternate cycles. Time excludes the mesh and the comparison. MiB is cumulative '
        'peak RSS including the original blocks for comparison.','',
        'The full free-space kernel has blocks [T, K] and [K, −T] when the two '
        'currents share the same basis. A test of the magnetic row can therefore '
        'use the electric row, exchanging electric and magnetic source columns and '
        'changing one sign. Do this only if no source and test share a triangle. '
        'For a pair split by a cut, add the missing source to the integration, '
        'using it only to complete the signed sum. Keep all local terms. Check the '
        'full set of original rows on the diagonal. Each formulation still requires '
        'both currents and both sets of radiation integrals.','',
        'Current is the ordinary direct integration and separate projection. Orbit '
        'projects straight from a physical row to single precision across all sectors. '
        'Cluster also assigns spatially adjacent rows together. Pair adds reuse '
        'to orbit. Ordered adds the same spatial ordering to pair. See '
        '[twins.py](../checks/twins.py) and [orbits.c](../checks/orbits.c).','',
        'Fold all sectors of the stated strip. Absolute and Frobenius relative changes '
        'are maxima over sectors against current, in the stored precision. The CPU '
        'ratio divides the mean current CPU time by this observation. R and C are '
        'the actual number of physical rows and columns integrated. Adjacent counts '
        'the source triangles checked to preserve local terms. Results concern matrix '
        'entries. They do not bound physical field error.']
    commands = []
    for _,items in groupby(rows,key=lambda r:r['options']):
        group = list(items)
        base = group[0]
        opts = base['options']
        assert len(group)==opts['cycles']*len(METHODS)
        control = sum(r['cpu_s'] for r in group if r['method']=='current')/opts['cycles']
        a,b = base['interval']
        intro.extend(['',f"## {opts['ghz']:g} GHz, test leaf {base['leaf']}, sources [{a}, {b})",'',
             f"{base['dof']:,} currents, {base['count']} leaves. The unmodified rectangle has "
             f"{base['layout']['total']:,} rows and {base['layout']['width']:,} columns. "
             f"Setup took {base['setup_s']:.3f} s.",'',
             '| Cycle | Method | R | C | Adjacent | Assembly s | Reduction s | CPU s | Wall s | Ratio | MiB | Absolute | Relative |',
             '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for r in group:
            t,lay = r['times'],r['layout']
            assert r['entries']==lay['kept']*lay['extended']
            assert r['relative']==max(v['relative'] for v in r['sectors'])
            assert r['peak']==max(v['peak'] for v in r['sectors'])
            intro.append(f"| {r['cycle']+1} | {r['method']} | {lay['kept']} | {lay['extended']:,} | "
                 f"{lay.get('adjacent','–')} | {t['assembly']:.3f} | {t['reduction']:.3f} | "
                 f"{r['cpu_s']:.3f} | {r['wall_s']:.3f} | {control/r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | "
                 f"{r['peak']:.4g} | {r['relative']:.4g} |")
        commands.append(f"  python -m checks.twin_trial {opts['ghz']:g} {opts['width']} --offset {opts['offset']} "
                        f"--threads {workers} --cycles {opts['cycles']} --tile {opts['tile']} || exit")
    intro.extend(['','## Repeat in tools/FULL_WAVE','',
                  'Use Zig 0.13.0 in PATH for the trial projector and retain the checkout.','',
                  '~~~bash',f'export OPENBLAS_NUM_THREADS={workers} OMP_NUM_THREADS={workers} MKL_NUM_THREADS={workers}',
                  '(',*commands,') >results/twin_sweeps.jsonl',
                  'python -m checks.twin_report results/twin_sweeps.jsonl','~~~',''])
    Path('results/TWINS.md').write_text('\n'.join(intro),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('filenames',nargs='+')
    write(**vars(p.parse_args()))
