"""Element counts, time, memory and each shell comparison at equal error."""
import csv
from pathlib import Path

import numpy as np

from .metrics import score
from .prism_cases import SPHERES
from .rocket_report import read


ROOT = Path('results')
DATA = ROOT/'prisms.jsonl'


def key(r):
    kind = 'w'+str(r['depth']) if r['method']=='prism' else 's'
    size = str(r['level'])+('v' if r['fit'] else 'i')
    return '-'.join([r['name'],size,kind])


def restore(r):
    x,y = [np.array(r[k],float).view(complex) for k in ('values','control')]
    assert x.shape==(len(r['az']),4) and y.shape==(len(x),2)
    v = score(x[:,:2],y)
    for k,a in v.items():
        np.testing.assert_allclose(a,r[k],atol=1.e-10)
    assert 0.<=r['details']['residual']<1.e-7
    return x,y


def fastest(rows):
    lines = ['## Fastest qualifying runs','',
        'Require the limit at **every** co-polar sample. Test the worst cases, including '
        'weak ones. Keep the fastest passing trial per method. All comparisons here '
        'are to a smooth analytical sphere or a GHOST cylinder. A passing magnitude '
        'test does not imply a passing phase test.','',
        '| Case | Limit dB | Method | Job | s | MiB | Worst dB | ΔF / peak |',
        '|:---|---:|:---|:---|---:|---:|---:|---:|']
    for name in [*SPHERES,'can']:
        for threshold in (3.,1.,.25):
            for method in ('prism','surfaces'):
                accepted = [r for r in rows if r['method']==method and r['name']==name and
                             max(r['worst_dB'],r['weak_worst_dB'])<=threshold]
                first = f'| {name} | {threshold:g} | {method} |'
                if not accepted:
                    lines.append(first+' no pass | — | — | — | — |')
                    continue
                r = min(accepted,key=lambda x:x['elapsed'])
                worst = max(r['worst_dB'],r['weak_worst_dB'])
                lines.append(first+f" {key(r)} | {r['elapsed']:.3f} | {r['peak_MiB']:.1f} | "
                             f"{worst:.4g} | {r['relative_complex_peak']:.4g} |")
    return lines


def write():
    records = read(DATA)
    assert len(records)==len(set(map(key,records)))==48
    rows = [r for r in records if r['case']=='physical shell']
    cpu, = {r['cpu'] for r in records}
    assert all(r['threads']==4 and r['system']=='linux' for r in records)
    lines = ['# Physical coatings with a prism interior','',
        'Compare a conforming Maxwell edge discretization in each material to '
        'the homogeneous surface formulations on the same physical interfaces. '
        'The exterior uses the same high-order integration. No impedance reduction. '
        'All surfaces use ordinary flat triangles. Both methods solve directly '
        'without symmetry. The prism method eliminates interior edges by sparse LU '
        'before the final dense boundary solve. This is an experiment. It has no '
        'general layer generator or guaranteed memory bound.','',
        f'Linux x64, {cpu}. Four native and BLAS workers on a four-core quota, '
        'fresh process per job. Wall time covers the interior and boundary matrix, '
        'all incident and receive waves, solution and residual evaluation. It excludes '
        'preparing matched geometries and controls. MiB is process peak RSS. Short '
        'checks, builds and analysis share this host. [All controls and complex fields](prisms.jsonl).','',
        '## Targets and meshes','',
        'Core radius 0.1 m on the spheres. Give each layer by outer radius in meters, '
        'relative permittivity and relative permeability. Each shell continues all the way '
        'around the core.','']
    for name,(ghz,media) in SPHERES.items():
        prop = ', '.join(f'({r:g}, {e}, {m})' for r,e,m in media)
        lines += [f'* {name}, {ghz:g} GHz. {prop}.']
    lines += ['* can, 1.2 GHz. The 5 mm magnetic dielectric on the '
        '[GHOST can](MERIDIANS.md). Keep the end-wall corners.','',
        'The number after the case name is the icosahedral subdivision level or '
        'cylinder mesh level. The suffix **v** scales the polyhedral volume to the '
        'smooth target for each interface, using only radial scaling on cylinders. '
        '**i** places sphere vertices on the smooth boundary. **w** and a number '
        'give the count of prism intervals through each physical layer. **s** is '
        'the surface equation. Levels and materials are in '
        '[the case generator](../checks/prism_cases.py). Use both VV and HH at '
        'all elevations and azimuths. Preserve cross channels in the raw file.','']
    lines += fastest(rows)
    lines += ['','## Full solves','',
        'Dense counts the final boundary unknowns. Total includes the eliminated '
        'field coefficients. Boundary, condensation, solution and total costs are '
        'wall seconds. Residual uses the entire uncondensed system, worst column. '
        'The [exception list](prism_misses.csv) includes all co-polar errors over 1 dB.','',
        '| Job | Faces | Total | Dense | Boundary s | Condense s | Solve s | All s | MiB | Relative residual | Within 1 dB | >3 dB | Worst dB | Weak worst dB | ΔF / peak | Cross m |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    values = {}
    with (ROOT/'prism_misses.csv').open('w',encoding='ascii',newline='') as fp:
        w = csv.writer(fp,lineterminator='\n')
        w.writerow(['case','az_deg','el_deg','pol','signed_dB','weak','error_m'])
        for r in rows:
            name = key(r)
            x,y = values[name] = restore(r)
            d = r['details']
            lines.append(f"| {name} | {r['faces']} | {d['dof']} | {d['dense']} | {d['boundary_s']:.3f} | "
                         f"{d.get('condense_s',0.):.3f} | {d['solution_s']:.3f} | {r['elapsed']:.3f} | "
                         f"{r['peak_MiB']:.1f} | {d['residual']:.3g} | {r['pct_1dB']:.2f}% | {r['over_3dB']} | "
                         f"{r['worst_dB']:.5g} | {r['weak_worst_dB']:.5g} | {r['relative_complex_peak']:.5g} | "
                         f"{r['cross_m']:.3g} |")
            db = 20.*np.log10(abs(x[:,:2]/y))
            for i,j in np.argwhere(abs(db)>1.):
                w.writerow([name,r['az'][i],r['el'][i],('VV','HH')[j],db[i,j],
                            int(abs(y[i,j])<.01*abs(y).max()),abs(x[i,j]-y[i,j])])
    lines += ['']
    for r in records:
        if r['case']=='refused':
            lines.append(f"* {key(r)} refused after {r['seconds']:.2f} s at {r['peak_MiB']:.1f} MiB. {r['reason']}")
    lines += ['','## Agreement on the same polyhedron','',
        'Use the surface solution as the comparison for each wedge run with a matching grid. '
        'The mathematical reference on that polyhedron is unknown.','',
        '| Job | Surface control | Worst dB | Weak worst dB | ΔF / peak |',
        '|:---|:---|---:|---:|---:|']
    for name,(x,y) in values.items():
        match = name.rsplit('-',1)[0]+'-s'
        if name==match or match not in values:
            continue
        a,b = values[match]
        np.testing.assert_array_equal(y,b)
        v = score(x[:,:2],a[:,:2])
        lines.append(f"| {name} | {match} | {v['worst_dB']:.5g} | {v['weak_worst_dB']:.5g} | "
                     f"{v['relative_complex_peak']:.5g} |")
    lines += ['','## Reproduce','',
        'Use the pinned meridian reference scripts in the checkout. The last command alone '
        'rescores the archive offline.','',
        '~~~bash','python -m checks.ghost_compare layer --prepare',
        'export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4','(']
    for r in records:
        extra = ' --fit' if r['fit'] else ''
        lines += [f"  python -m checks.prism_cases {r['name']} {r['level']} {r['method']} "
                  f"--subdivisions {r['depth']}{extra} || exit"]
    lines += [') >'+str(DATA),'python -m checks.prism_report','~~~','']
    (ROOT/'PRISMS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    write()
