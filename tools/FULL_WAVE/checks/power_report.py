"""Tabulate one-direction energy diagnostics against a separately solved sphere."""
from argparse import ArgumentParser
from pathlib import Path
from .rocket_report import read


def write(files):
    data = [r for file in files for r in read(file)]
    ok = [r for r in data if r['case']=='power']
    assert all(r['threads']==r['options']['threads']==1 and r['cpu']==ok[0]['cpu'] for r in data)
    lines = ['# Energy budget for all incident polarizations','',
             f"Linux x64 on {ok[0]['cpu']}, one native and BLAS thread. Each row runs "
             'in a new process. Wall time covers the original solve with the power check. '
             'Check time is the additional spherical integration, included in the wall '
             'time. CPU seconds include the original solve and check. Reference time is '
             'a separate full bistatic solve. Peak MiB covers the whole process. '
             'These accuracy checks ran at reduced priority, overlapping rim and '
             'tensor tests within a four-core quota.','',
             'Use [balance.py](../checks/balance.py) for the physical targets. M takes '
             'the first independent illumination of a monostatic run. B uses a fixed '
             'transmitter at 29° azimuth and 16° elevation. Record its actual direction '
             'and polarization vectors after all symmetry transformations. The check '
             'retains the two transmit currents and integrates a series of receive '
             'directions without a second factorization. It handles nonzero cross terms '
             'in the two Hermitian power matrices. See [the derivation](../METHOD.md#polarization-and-power).','',
             'Independently call the public bistatic API over a rotated product grid. '
             'At the forward direction the receive H vector points opposite the transmit '
             'H vector. Compute scalar powers for V, H, V+H and V+jH in the recorded basis. '
             'Recover both full matrices from these real powers. ΔE and ΔS measure the '
             'operator norm of each matrix difference divided by the larger extinction '
             'or scattering norm from the original call. These measure consistency, '
             'including reconstruction of physical currents from sectors. They do not '
             'measure physical RCS error.','',
             '| Target | Cut | GHz | Minimum | Algorithm | DOF | Rays | Wall s | Check s | CPU s | Ref s | MiB | ΔE | ΔS |',
             '|:---|:---|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in ok:
        lines.append(f"| {r['name']} | {'B' if r['fixed'] else 'M'} | {r['ghz']:g} | {r['options']['minimum']} | "
                     f"{r['algorithm']} | {r['dof']:,} | {r['plan']['samples']} | {r['wall_s']:.3f} | "
                     f"{r['power']['seconds']:.3f} | {r['cpu_s']:.3f} | {r['reference_s']:.3f} | "
                     f"{r['peak_MiB']:.1f} | {r['extinction_error']:.3g} | {r['radiation_error']:.3g} |")
    lines.extend(['','## Energy errors','',
              'The smaller and larger absorption eigenvalues give the extrema over all '
              'unit Jones vectors. Units are square meters. A lossless model should '
              'give zero absorption. A passive one should have nonnegative absorption '
              'for every such vector. Violation and quadrature change use the same '
              'normalization as the matrix checks. The residual is the relative error '
              'in the linear solve or its independent projection. All alerts appear in '
              'the raw JSON records.','',
              '| Target | Cut | Minimum | Law | Least m² | Greatest m² | Scale m² | Violation | Quadrature change | Residual | Power alert |',
              '|:---|:---|---:|:---|---:|---:|---:|---:|---:|---:|:---|'])
    for r in ok:
        q = r['power']
        a,b = q['absorption_eigenvalues_m2']
        alert = any(z.startswith(('Lossless power','Negative apparent','Far-field power')) for z in r['alerts'])
        lines.append(f"| {r['name']} | {'B' if r['fixed'] else 'M'} | {r['options']['minimum']} | {q['law']} | "
                     f"{a:.4g} | {b:.4g} | {q['scale_m2']:.4g} | {q['relative_violation']:.4g} | "
                     f"{q['quadrature_change']:.3g} | {r['residual']:.3g} | {'yes' if alert else 'no'} |")
    lines.append('')
    for r in data:
        if r['case']=='refused':
            lines.append(f"* {r['name']} refused at {r['seconds']:.2f} s, {r['peak_MiB']:.1f} MiB. {r['reason']}")
    lines.extend(['','## Reproduce from tools/FULL_WAVE','',
          '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
          'python -m unittest checks.test_power'])
    for file in files:
        lines.append('(')
        for r in read(file):
            lines.append(f"  nice -n 12 python -m checks.power_cases {r['name']} --ghz {r['ghz']:g} "
                         f"--minimum {r['options']['minimum']} --order {r['order']}"+
                         (' --fixed' if r['fixed'] else '')+' || exit')
        lines.append(') >'+file)
    lines.extend(['python -m checks.power_report '+' '.join(files),'~~~',''])
    Path('results/POWER.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    write(**vars(p.parse_args()))
