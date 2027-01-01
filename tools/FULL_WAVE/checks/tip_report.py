"""Compare local grading and MFIE weighting on fixed interior probes."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from .large_pec import load
from .rocket_suite import detail
from .rocket_report import read
from .tip_trial import LIMITS,PRACTICE


ROOT = Path('results')
FIELDS = ROOT/'tip_fields.csv'
MISSES = ROOT/'tip_misses.csv'


def name(r):
    return f"{r['name']}-{r['ghz']:g}-{r['method']}"


def reference(r):
    if r['name']=='rocket':
        return load(f"tight-{r['ghz']:g}",'current_fields.csv')[:,:2]
    return fields(name(dict(r,method='ghost')))


def collect(rows):
    with FIELDS.open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['run','degree']+[f'{pol}_{c}_m' for pol in ('VV','HH','VH','HV') for c in ('re','im')])
        def put(tag,a):
            for i,v in enumerate(a):
                w.writerow([tag,i,*np.ascontiguousarray(v).view(float),*['']*(8-2*len(v))])
        for r in rows:
            if r['case']=='tips':
                put(name(r),np.load(r['save'],allow_pickle=False))
            elif r['case']=='ghost':
                with np.load(r['save'],allow_pickle=False) as data:
                    put(name(r),data['field'])
                    put(name(r)+'-half',data['old'])


def fields(tag):
    with FIELDS.open(encoding='ascii') as f:
        a = np.array([[c for c in row[1:] if c] for row in csv.reader(f) if row[0]==tag],float)
    np.testing.assert_array_equal(a[:,0],np.arange(360 if tag.startswith('rocket') else 181))
    return np.ascontiguousarray(a[:,1:]).view(complex)


def write(files,store):
    rows = [r for path in files for r in read(path)]
    if store:
        collect(rows)
    cpu, = {r['cpu'] for r in rows}
    assert len(rows)==len({name(r) for r in rows})
    assert all(r['system']=='linux' and r['threads']==(1 if r['case']=='ghost' else 4) for r in rows)
    assert all(r['sides']==96 and r['panels']==32 for r in rows)
    main = {(r['name'],r['ghz']):r for r in rows if r['method']=='plain'}
    lines = ['# Does the field vanish behind the nose?','',
        f'Linux x64, {cpu}, four-core quota. Each run in a new process. GHOST used one '
        'worker and one BLAS thread. Other cases used four native and BLAS workers. '
        'Time covers both GHOST resolutions or one remesh and solve with diagnostics. '
        'The prototype also records local element sizes. MiB is process peak resident '
        'memory. The cone and ogive controls overlapped a low-priority single-worker '
        'Bempp check, including compilation. Rocket tests overlapped low-priority '
        'one-worker geometry plans, regression checks, a frozen-sector replay and '
        'short prismatic element trials. Compare actual fields separately from '
        'cancellation inside the body.','',
        '## Test design','',
        'Use a 61 mm radius cylinder extending down to −300 mm with a 310 mm straight '
        'cone or a 340 mm parabolic ogive. The [piecewise linear meridian](../checks/tip_trial.py) '
        'is the same for GHOST and the 96-sided 3-D input. Neither GHOST calculation '
        'contains the polygonal approximation in azimuth. Use a 2.4 GHz monostatic '
        'polar cut every degree from 0° to 180°. Compare GHOST 16 to GHOST 32, and '
        'all 3-D results to GHOST 32. Force 3-D panels on a symmetry sector, without '
        'a circular shortcut. A separate [rocket comparison](CURRENT.md) uses 360 '
        'azimuths on the equator. Its control is the finer tight run and could share bias.','',
        'Plain uses the solver’s original tip handling. A tip that would have been '
        'selected on the whole CAD mesh may be on a symmetry cut and escape this '
        'rule. The three local variants find isolated cone points with incident '
        'angle sum below 300° away from marked creases before cutting. At distance '
        'd from such a point, limit edge targets by a h + b d, with h the bulk size. '
        'Other cases leave tip handling unchanged. The last column gives the magnetic '
        'fraction of the combined equation. Pure electric with separate CHIEF fitting '
        'is an additional check. Fine decreases h and increases quadrature order.','',
        '| Case | a | b | Magnetic fraction |',
        '|:---|---:|---:|---:|']
    for mode in dict.fromkeys(r['method'] for r in rows if r['case']!='ghost'):
        a,b = LIMITS.get(mode) or ('–','–')
        lines.append(f'| {mode} | {a} | {b} | {PRACTICE.get(mode,.03):g} |')
    lines += ['','## Every co-polar sample','',
        'Below −40 dB relative to the joint control peak at each frequency report '
        'weak samples separately. ΔF is the largest complex change relative to peak. '
        'Cross is absolute nominal-null leakage in meters. See [the fields](tip_fields.csv) '
        'and [every difference over 1 dB](tip_misses.csv).','',
        '| Body, GHz, case | Currents | s | MiB | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak | Cross m |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    probes,notes = [],[]
    with MISSES.open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['run','angle','channel','signed_dB','weak','absolute_m'])
        for r in rows:
            tag = name(r)
            if r['case']=='refused':
                notes.append(f"* {tag} — {r['reason']}")
                lines.append(f"| {tag} | refused | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | – | – | – | – | – | – | – | – | – |")
                continue
            control = reference(r)
            n,leak = '–','–'
            if r['case']=='ghost':
                x = fields(tag+'-half')
            else:
                assert r['case']=='tips'
                x = fields(tag)
                leak = f"{abs(x[:,2:]).max():.3g}"
                d = r['details']
                n = f"{d['dof']:,}"
                baseline = main[r['name'],r['ghz']]
                np.testing.assert_array_equal(baseline['probes'],r['probes'])
                which = int(np.argmax(baseline['probe_peaks']))
                same = r['probe_peaks'][which]
                peak = d['interior']
                sizes = {q['left']:q for q in r['tips'].get('neighborhoods',[])}
                near = sum(q['triangles'] for k,q in sizes.items() if k<8.)
                med = sizes.get(0.,{}).get('median')
                med = '–' if med is None else f'{med:.4f}'
                probes.append(f"| {tag} | {len(r['tips']['points'])} | {near} | {med} | "
                    f"{peak['min_clearance_m']/r['tips']['h']:.3f} | {which} | {same:.5g} | "
                    f"{peak['max_field']:.5g} | {peak['rms_field']:.5g} | {d['relative_residual']:.4g} |")
                notes += [f"* {tag} — {v}" for v in d['alerts']]
            err = detail(x,control)
            for k in ('above_floor','worst_dB','weak_worst_dB','relative_complex_peak'):
                np.testing.assert_allclose(err[k],r[k],rtol=1.e-10,atol=1.e-10)
            lines.append(f"| {tag} | {n} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | "
                     f"{err['above_floor']} | {err['pct_1dB']:.2f}% | {err['over_3dB']} | "
                     f"{err['worst_dB']:.4f} | {err['looks']-err['above_floor']} | {err['weak_over_3dB']} | "
                     f"{err['weak_worst_dB']:.4f} | {err['relative_complex_peak']:.4g} | {leak} |")
            a,b = x[:,:2],control[:,:2]
            peak = abs(b).max()
            difference = 20.*np.log10(np.maximum(abs(a),1.e-15*peak)/np.maximum(abs(b),1.e-15*peak))
            for i,j in np.argwhere(abs(difference)>1):
                w.writerow([tag,i,('VV','HH')[j],difference[i,j],int(abs(b[i,j])<.01*peak),abs(a[i,j]-b[i,j])])
    lines += ['','## Track interior cancellation on the original 20 probes','',
        'Keep the physical locations selected by plain, recheck enclosure and '
        'clearance after every change, and exclude the separate 20 CHIEF fitting '
        'points. Use each location’s peak over sampled directions and polarizations. '
        'Plain worst is the zero-based index of the worst original point. Same point '
        'gives the peak at that fixed probe. Max and RMS cover the set of check points. '
        'All three are relative to unit incident amplitude. Near counts triangles with '
        'centers closer than 8 h to an isolated tip. The median longest edge divided by h '
        'is restricted to centers within 2 h. Both counts refer to the mesh before fitting.','',
        '| Run | Tips | Near | Median / h | Min gap / h | Plain worst | Same point | Max | RMS | Residual |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*probes,'',
        '## Alerts and refusals','',*(notes or ['None.']),'','## Repeat in tools/FULL_WAVE','',
        'Make the plain run first for each mesh family. Retain the tight controls '
        'from CURRENT before testing the assembly. Omit `--collect` to use retained fields.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4']
    for path in files:
        lines.append('(')
        for r in read(path):
            single = 'OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 ' if r['case']=='ghost' else ''
            lines.append(f"  {single}python -m checks.tip_trial {r['name']} {r['method']} --ghz {r['ghz']:g} || exit")
        lines.append(') >'+path)
    lines += ['python -m checks.tip_report --collect '+' '.join(files),'~~~','']
    (ROOT/'TIPS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    p.add_argument('--collect',action='store_true',dest='store')
    write(**vars(p.parse_args()))
