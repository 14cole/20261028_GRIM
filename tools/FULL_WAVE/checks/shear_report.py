"""Collect skew-prism results for a plane stack independently of curved-body scattering."""
from itertools import product
from pathlib import Path
from .rocket_report import read
from .sheared import NAMES,COUNTS,SIDES,SLOPES


ROOT = Path('results')


def make():
    rows = read(ROOT/'sheared.jsonl')
    by = {(q['name'],q['side'],q['n'],q['s']):q for q in rows}
    assert len(by)==len(rows) and set(by)==set(product(NAMES,SIDES,COUNTS,SLOPES))
    assert all(q['case']=='shear' and q['threads']==1 and q['system']=='linux' for q in rows)
    cpu, = {q['cpu'] for q in rows}
    maximum = max(q['normal_check'] for q in rows)
    res = max(q['residual'] for q in rows)
    assert maximum<1.e-7 and res<1.e-7 and max(q['largest'] for q in rows)<1.+2.e-8
    lines = ['# Effect of tilted prism edges on the reflection of a flat layer','',
             'The [periodic Maxwell cell](PLANE.md) has the same exterior lattice, materials and '
             'layer thickness for any horizontal offset between the top and bottom triangles. '
             'Slide the top along x by s times the layer height. Use the same slope on each '
             'interval. Translation of the outgoing and incoming traces changes both phases '
             'equally. The exact reflection in their ratio is unchanged. The calculation '
             'tests TE and TM at 0° to 85° in 5° steps and bearings 0° to 345° in 15° steps. '
             'The boundary admits only the two specular plane waves.','',
             '## Independent normal-incidence result','',
             'The usual transverse coefficient is constant in height. For a unit reference '
             'coordinate w across one interval and linear tangential field Eₓ(w), the covariant '
             'map gives E_z = C − s Eₓ(w). The vertical equation sets C to s times the mean '
             'of Eₓ. Integrating the remaining E_z² gives s² times the square of the end-to-end '
             'change in Eₓ divided by 12. In the dimensionless Maxwell matrix this replaces '
             'the coefficient 1/(μ k d) of the difference term with '
             '(1 − ε μ (k d s)²/12)/(μ k d), where d is the interval thickness. '
             'The y polarization is unchanged. Rotate this pair back into TE and TM. '
             'The resulting two-by-two reflection matrix agreed with the full cell to '
             f'{maximum:.4g} maximum absolute difference. The largest equation residual was '
             f'{res:.4g}. With lossless air both singular values stayed within 2e−8 of unity. '
             'This check concerns the actual discrete equations. The exact physical solution '
             'has no normal electric field at normal incidence.','',
             '## Selected normal-incidence errors','',
             'For the [2 mm layer](../checks/plane_prism.py) with εᵣ = 2.72 − 0.08j and '
             'μᵣ = 1.15 − 0.02j use 1.5, 4 and 10 GHz respectively. Give the absolute '
             'complex difference of the x component of reflection from the exact value '
             'for one through eight equal intervals. Horizontal edges use side 0.1 below.','',
             '| Stack | Slope | 1 | 2 | 4 | 8 |',
             '|:---|---:|---:|---:|---:|---:|']
    for name,s in product(NAMES[:3],SLOPES):
        vals = [by[name,.1,n,s] for n in COUNTS]
        lines.append(f'| {name} | {s:g} | '+' | '.join(f"{v['normal_error']:.5g}" for v in vals)+' |')
    lines += ['','## All cell trials','',
              f'Linux x64, {cpu}, one low-priority BLAS thread on a shared four-core quota. '
              'Wall and process CPU seconds include each periodic solve, transfer and port checks. '
              'MiB is the peak process RSS including earlier cases. All [individual trials](sheared.jsonl) '
              'include layer data and passivity tests. Air and matched use the [original stacks](PLANE.md).','',
              'h is the longest horizontal side in vacuum wavelengths. n counts subdivisions per '
              'material. Flat is the worst absolute complex error of the unsheared thickness model '
              'without tangential discretization. Cell includes all four reflection coefficients. '
              'Cross is the largest unwanted coupling. The dB columns use the diagonal only, '
              'split at 0.01 of unit incident amplitude. All cross-polar controls vanish. '
              'Angles identify the largest complex cell discrepancy as incidence and bearing.','',
              '| Stack | h | n | s | Wall s | CPU s | MiB | Flat | Cell | Cross | At | dB | >3 | Weak | Weak dB |',
              '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|---:|']
    for r in rows:
        weak = r['looks']*2-r['main']
        value = f"{r['weak_dB']:.4g}" if weak else '–'
        lines += [f"| {r['name']} | {r['side']} | {r['n']} | {r['s']:g} | "
                  f"{r['seconds']:.5f} | {r['cpu_s']:.5f} | {r['peak_MiB']:.1f} | "
                  f"{r['max_flat']:.4g} | {r['error']:.4g} | {r['cross']:.4g} | "
                  f"{r['theta']:g}° {r['bearing']:g}° {r['pol']} | {r['worst_dB']:.5g} | "
                  f"{r['over3']} | {weak} | {value} |"]
    lines += ['','## Interpretation and reproduction','',
              'A material can be electrically thin along its normal while a long miter badly '
              'underresolves phase along a tilted edge. A flat thickness check alone cannot '
              'detect this. The test gives a mechanism for error. It does not apportion error '
              'between this mechanism, diffraction, trace discretization and the actual corner shape.','',
              '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
              'nice -n 19 python -m checks.sheared >results/sheared.jsonl',
              'python -m checks.shear_report','~~~','']
    (ROOT/'SHEAR.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    make()
