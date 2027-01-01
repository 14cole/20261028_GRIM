"""Field and energy tests of pulse Galerkin, scaled and radiation-only dyads."""
from argparse import ArgumentParser
import csv
import io
from pathlib import Path

import numpy as np

from .rocket_report import read
from .tensor_cases import compare

ROOT = Path('results')


def integral(records):
    s = ['## Quadrature of a pair of cubes','',
         'In cell units integrate the scalar Green function against the product of '
         'three triangular weights. Move one or two derivatives to the weights. '
         'Differentiate each once for a mixed derivative. Differentiate twice '
         'for a diagonal derivative, giving planes at offsets −1, 0 and 1 with '
         'weights 1, −2 and 1. Split each interval at its middle. Use Duffy '
         'maps for subdomains touching the origin. See [the prototype](../checks/galerkin.py).','',
         'Test every nonnegative ordered offset with maximum coordinate through '
         f"seven cells, {records[0]['offsets']} pairs. Use order {records[0]['reference']} per axis "
         'as the numerical reference. Traces must equal twice the squared wavenumber '
         'times the averaged scalar potential minus the unit self contribution. '
         'Report the largest absolute discrepancy including all entries. Axis tests '
         'vanishing first derivatives by reflection. The wall, CPU and peak columns '
         'cover all methods in one process at each wavenumber.','',
         '| kd | Order | Dyad | Curl | Trace | Axis | Wall s | CPU s | MiB |',
         '|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in records:
        for a in r['checks']:
            s.append(f"| {r['kd']} | {a['order']} | {a['dyad']:.4g} | {a['curl']:.4g} | "
                     f"{a['trace']:.4g} | {a['axis']:.4g} | {r['seconds']:.2f} | "
                     f"{r['cpu_s']:.2f} | {r['peak_MiB']:.1f} |")
    s += ['','Each entry below compares an implementation to the same doubly '
          'averaged reference. Near means maximum coordinate at most three. '
          'The other formulations aim to approximate the physical field and '
          'need not equal this particular testing functional.','',
          '| kd | Method | Near dyad | Near curl | Far dyad | Far curl |',
          '|:---|:---|---:|---:|---:|---:|']
    for r in records:
        for mode,m in r['methods'].items():
            s.append(f"| {r['kd']} | {mode} | {m['near']['dyad']:.4g} | {m['near']['curl']:.4g} | "
                     f"{m['far']['dyad']:.4g} | {m['far']['curl']:.4g} |")
    return s


def values(r,name):
    return np.ascontiguousarray(r[name],float).view(complex)


def sweep(rows,title,writer):
    s = ['',f'## {title}','',
         '| Medium | ka | Grid | Form | DOF | Wall s | CPU s | MiB | Residual | Balance | Worst dB | % ≤1 dB | >3 | Weak dB | Weak >3 | ΔF / peak | Alerts |',
         '|:---|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    refusals = []
    for r in rows:
        name,ka,mode,grid = (r[k] for k in ('medium','ka','method','resolution'))
        if r['case']=='pulse_refused':
            refusals.append(f"* {name} ka {ka}, {grid}, {mode}. {r['reason']} "
                            f"({r['seconds']:.3f} s wall, {r['cpu_s']:.3f} s CPU, {r['peak_MiB']:.1f} MiB).")
            continue
        assert r['case']=='pulse'
        d = r['detail']
        assert d['method']=='volume'
        score = compare(values(r,'test'),values(r,'truth'),False)
        for key in ('worst_dB','weak_worst_dB','all_complex_peak','pct_1dB','over_3dB','weak_over_3dB'):
            np.testing.assert_allclose(score[key],r[key],rtol=1.e-10,atol=1.e-11)
        for z in score['misses']:
            writer.writerow([name,ka,grid,mode]+[z[k] for k in ('az','el','channel','weak','dB','delta_m')])
        power = max(a['power_check']['relative_violation'] for a in [d,d.get('coarser',d)])
        alert = len(d['alerts'])+len(d.get('coarser',{}).get('alerts',[]))
        cells = str(max(d['shape']))
        if 'coarser' in d:
            cells = str(max(d['coarser']['shape']))+' / '+cells
        s.append(f"| {name} | {ka} | {cells} | {mode} | {d['dof']:,} | "
                 f"{r['wall']:.3f} | {r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | "
                 f"{d['relative_residual']:.3g} | {power:.3g} | {score['worst_dB']:.5g} | "
                 f"{score['pct_1dB']:.3f} | {score['over_3dB']} | {score['weak_worst_dB']:.5g} | "
                 f"{score['weak_over_3dB']} | {score['all_complex_peak']:.5g} | {alert} |")
    if refusals:
        s += ['','### Refusals','']+refusals
    return s


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('--normal',action='store_true')
    p.add_argument('--fine',action='store_true')
    args = p.parse_args()
    integrals = read(ROOT/'pulse_quadrature.jsonl')
    cases = [('small','A single grid')]
    if args.normal:
        cases.append(('normal','Standard grids'))
    if args.fine:
        cases.append(('fine','Fine grids'))
    batches = {key:read(ROOT/f'pulse_{key}.jsonl') for key,title in cases}
    records = sum(batches.values(),[])
    assert [r['kd'] for r in integrals]==[0.,.21,.524]
    host = records[0]['cpu']
    assert all(r['cpu']==host and r['system']=='linux' and r['threads']==1
               for r in records+integrals)
    lines = ['# Volume pulse integration and energy balance','',
             f'Linux x64 on {host}. Four-core quota. Each run used one low-priority '
             'worker with one BLAS thread, concurrent with other work. Wall and CPU '
             'seconds for field tests cover the solver. Peak process MiB includes '
             'the reference. A new process runs each field calculation.','',
             '* Center uses the shipping collocation rule, integrating over nearby source '
             'cells and using points at larger offsets.',
             '* Scaled multiplies the distant interactions by 1 − (kd)²/12 + 11(kd)⁴/3600, '
             'the spherical mean of the squared cell form factor through fourth order.',
             '* Radiation replaces only the imaginary dyad and real curl at all offsets '
             'by this factor times the point kernel. At the origin take the regular '
             'limit of these parts. This tests the radiation identity independently '
             'of the near reactive field.',
             '* Cell integrates both source and receiver cubes at near offsets with '
             'order eight and uses the scaled point kernel farther away.','']
    lines += integral(integrals)
    lines += ['','## Physical controls','',
              'All targets are dielectric spheres of radius 0.1 m at (0.037, −0.083, 0.024) m. '
              'The electric, magnetic and dense cases are lossless with (ε, μ) equal to '
              '(2.25, 1), (2.25, 1.18) and (3.75, 1). Mapped and radial use the lossy '
              '[tensor controls](TENSORS.md) with a linear shift of the uniform profile '
              'or a smooth shift of the radial profile. Compare with the Bessel series or '
              'the independent radial integration. The largest change between the two '
              f"reference evaluations was {max(r['reference_change_m'] for r in records):.5g} m.",'',
              'Compare the same bistatic grid of 24 azimuths and seven elevations in all '
              'four polarizations. The transmitter is at 23° azimuth and 17° elevation. '
              'Separate returns through 40 dB below the exact peak from weaker responses. '
              'Ignore exact symmetry zeros for dB, retaining all channels in the complex '
              'maximum relative to peak. See [every discrepancy above 1 dB](pulse_misses.csv).','',
              'For the two-grid methods, score the delivered field after any accepted '
              'extrapolation. DOF and residual describe the finer direct grid. The alert '
              'count includes both grids. Balance is the larger relative optical-theorem '
              'violation before extrapolation. For a lossy case this tests only negative '
              'apparent absorption. Small balance errors alone say little about the '
              'angular pattern.']
    out = io.StringIO()
    writer = csv.writer(out,lineterminator='\n')
    writer.writerow(['medium','ka','grid','form','az_deg','el_deg','channel','weak','change_dB','abs_error_m'])
    for key,title in cases:
        lines += sweep(batches[key],title,writer)
    lines += ['','## Reproduce in tools/FULL_WAVE','','~~~bash',
              'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
              '(for kd in 0 .21 .524; do nice -n 19 python -m checks.pulse_integral "$kd" || exit; done) >results/pulse_quadrature.jsonl']
    for key,title in cases:
        lines.append('(')
        for r in batches[key]:
            lines.append(f"  nice -n 19 python -m checks.cell_pulse {r['medium']} {r['ka']} "
                         f"{r['resolution']} {r['method']} --order {r['params']['order']} "
                         f"--subdivision {r['subdivision']} || exit")
        lines.append(f') >results/pulse_{key}.jsonl')
    lines += ['python -m checks.pulse_report'+(' --normal' if args.normal else '')+
              (' --fine' if args.fine else ''),'~~~','']
    (ROOT/'pulse_misses.csv').write_text(out.getvalue(),encoding='utf8')
    (ROOT/'PULSE.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    main()
