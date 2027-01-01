"""Rescore complex public solver fields against the layered spherical series."""
from pathlib import Path

import numpy as np

from .metrics import score
from .prism_cases import SPHERES
from .rocket_report import read
from .sweeps import exact


def write():
    rows = read(Path('results/prism_public.jsonl'))
    assert len(rows)==len(SPHERES)*3
    indexed = {(r['name'],r['depth']):r for r in rows}
    cpu, = {r['cpu'] for r in rows}
    assert all(r['system']=='linux' and r['threads']==r['options']['threads']==1 for r in rows)
    lines = ['# Public prism option on physical spherical layers','',
        f'Linux x64 on {cpu}, four-core quota. Each call ran in a fresh process '
        'on one low-priority worker during a larger coating job. Use these timings '
        'as observations under contention. They include remeshing and setup through '
        'production of the four complex channels. Peak process MiB includes the input '
        'and the exact comparison.','',
        'Use a sphere with a 100 mm PEC core. Start with the same level-three faceted '
        'core in all runs. Enter the materials below as a uniform automatic stack. '
        'List the outside radius of each material region in meters. The control is '
        'the [layered sphere series](../orchestration/reviews/UPD-264/exact.py) '
        'on the ideal smooth sphere.','',
        '| Name | GHz | Radius m | εᵣ | μᵣ |','|:---|---:|---:|---:|---:|']
    for name,(g,layers) in SPHERES.items():
        for radius,e,m in layers:
            lines.append(f'| {name} | {g:g} | {radius:g} | {e:g} | {m:g} |')
    lines += ['','All calls use survey settings. Surface denotes coupled surface equations. '
              'Integers give the number of prism intervals per material. Evaluate 87 directions '
              'in each run. Both co-polar channels have the same nonzero exact amplitude, '
              'so all are above the scoring floor. Report cross-polar leakage in meters '
              'because both exact cross channels vanish. Depth is the maximum absolute '
              'complex reflection discrepancy in the [flat-stack test](PLANE.md). '
              'The complex column gives the largest co-polar field discrepancy divided '
              'by the magnitude of the exact field. The last column counts solver alerts.','',
              '| Case | Model | DOF | s | MiB | Residual | Depth | Worst dB | Within 1 dB | Complex | Cross m | Alerts |',
              '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for name,(g,layers) in SPHERES.items():
        expected = exact.sphere(.1,layers,g)
        for n in (0,1,2):
            r = indexed[name,n]
            d = r['details']
            z = np.array(r['values']).view(complex)
            assert z.shape==(87,4)
            np.testing.assert_allclose(complex(*r['exact']),expected,atol=1.e-12)
            s = score(z[:,:2],expected)
            assert s['above_floor']==174
            depth = f"{d['prisms']['depth_check']['maximum']:.3g}" if n else '–'
            lines.append(f"| {name} | {n or 'Surface'} | {d['dof']:,} | {r['elapsed']:.3f} | "
                         f"{r['peak_MiB']:.1f} | {d['relative_residual']:.3g} | {depth} | "
                         f"{s['worst_dB']:.4g} | {s['pct_1dB']:.2f}% | {s['relative_complex_peak']:.4g} | "
                         f"{abs(z[:,2:]).max():.4g} | {len(d['alerts'])} |")
    lines += ['','The default surface equations gave the smaller worst magnitude '
        'error and the smaller complex discrepancy on all four shapes. Doubling '
        'the intervals through each material did little for these cases. Look at '
        'the angular mesh and the underlying shape as well. These are checks of '
        'the complete solver with independent physical controls. The surface '
        'and prism options can produce different discretizations.','',
        '## Repeat in tools/FULL_WAVE','',
        '[Individual complex fields, controls, warnings and timing](prism_public.jsonl).','',
        '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        '(','for name in thin dip strong double; do','  for n in 1 2 0; do',
        '    nice -n 19 python -m checks.prism_public "$name" "$n" || exit',
        '  done','done',') >results/prism_public.jsonl',
        'python -m checks.prism_public_report','python -m unittest checks.test_prism_api','~~~','']
    Path('results/PRISM_API.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    write()
