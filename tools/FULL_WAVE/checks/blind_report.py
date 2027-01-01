"""Recompute all blind scores including the per-frequency publication decision."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from fullwave.refinement import compare_samples,phase,MAIN,WEAK
from .blind import labels,receive,GHOST
from .rocket_report import read
from .metrics import score
from .uncertainty import score as counts,aggregate


ROOT = Path('results')


def pair(r):
    coarse,fine = (np.array(r[k],float).view(complex) for k in ('coarse','fine'))
    assert coarse.shape==fine.shape==(len(receive()[0]),4)
    return coarse,fine


def bands(x,y,record):
    m = score(x,y)
    for k,v in m.items():
        np.testing.assert_allclose(v,record[k],rtol=1.e-11,atol=5.e-12)
    return (f"{m['above_floor']} | {m['pct_1dB']:.2f}% | {m['over_3dB']} | {m['worst_dB']:.4f} | "
            f"{m['looks']-m['above_floor']} | {m['weak_over_3dB']} | {m['weak_worst_dB']:.4f} | "
            f"{m['relative_complex_peak']:.5g}")


def local(f,c):
    s = compare_samples(f,c)
    active = s.stronger>=s.peak*1.e-4
    return active & ((abs(s.db)>np.where(s.main,1.,3.)) |
                     (s.relative>np.where(s.main,MAIN,WEAK)))


def collect(rows,controls,w):
    az,el = receive()
    w.writerow(['test','azimuth_deg','elevation_deg','channel','weak','coarse_real_m','coarse_imag_m',
                'test_real_m','test_imag_m','reference_real_m','reference_imag_m',
                'signed_dB','phase_deg','error_m','point_warning','control_change_dB'])
    summary = []
    phase_rows = []
    flags = {key:[] for key in ('main','weak')}
    for row in rows:
        name = row['name']
        if row['case']!='test':
            continue
        control = controls[name]
        if control['case']!='control':
            continue
        z,y = pair(control)
        c,x = pair(row)
        line = bands(x,y,row['scores'])
        p = compare_samples(x,y,reference=True)
        s = compare_samples(z,y,reference=True)
        angle = phase(x,y,p.peak)
        assert np.isfinite(angle).all()
        flag = local(x,c)
        main = counts(p.db,p.main,flag)
        weak = counts(p.db,~p.main,flag)
        flags['main'].append(main)
        flags['weak'].append(weak)
        passed = not (main['off'] or weak['off'] or 100*main['within']<99*main['count'])
        assert passed==(row['gate']=='pass')
        summary.append(f"| {name} | {line} | {'Pass' if passed else 'Fail'} |")
        phase_rows.append(f"| {name} | {abs(y[:,2:]).max():.5g} | "
                          f"{np.max(abs(angle[p.main])):.4f} | {np.max(abs(angle[~p.main]),initial=0.):.4f} | "
                          f"{main['missed']} | {weak['missed']} | "
                          f"{int(((abs(p.db)>3.)&(abs(s.db)>1.)).sum())} |")
        for i,j in np.ndindex(p.db.shape):
            w.writerow([name,az[i],el[i],('VV','HH','VH','HV')[j],int(not p.main[i,j]),
                        c[i,j].real,c[i,j].imag,x[i,j].real,x[i,j].imag,y[i,j].real,y[i,j].imag,
                        p.db[i,j],angle[i,j],abs(p.delta[i,j]),int(flag[i,j]),s.db[i,j]])
    warning = []
    for key,items in flags.items():
        if not items:
            continue
        m = aggregate(items)
        warning.append(f"| {key} | {m['count']} | {m['within']} | {m['off']} | {m['flags']} | "
                       f"{m['good_flags']} | {m['missed']} | {m['quiet']:.4f} | {m['worst']:.4f} |")
    return summary,phase_rows,warning


def controls(rows):
    """Retain GHOST's original refusal and use a separate trace reference."""
    fallback = ROOT/'annulus_selected.jsonl'
    if not fallback.is_file():
        return rows
    extra, = read(fallback)
    assert extra['case']=='control' and extra['name']=='annulus'
    assert extra['threads']==1 and extra['source']=='Müller'
    original, = [row for row in rows if row['name']=='annulus']
    assert original['case']=='no_control' and original['ghz']==extra['ghz']
    return [extra if row is original else row for row in rows]


def write(only):
    groups = ['blind_control']+([] if only else ['blind_test'])
    data = {k:read(ROOT/(k+'.jsonl')) for k in groups}
    for name,rows in data.items():
        assert [r['name'] for r in rows]==labels()
        assert all(r['threads']==(1 if name=='blind_control' else 4) for r in rows)
    cpu, = {r['cpu'] for rows in data.values() for r in rows}
    refs = {r['name']:r for r in controls(data['blind_control'])}
    alternate = 'source' in refs['annulus']
    methods = {name:('meridian' if name in GHOST else 'multipole') for name in labels()}
    lines = ['# Four-channel holdouts','',
        'The targets, directions and solver settings were fixed in [the driver](../checks/blind.py) '
        'before running the comparison. They were excluded from parameter selection. '
        'No interpolation between angular samples. Every receiver direction uses VV, HH, VH, HV '
        'in that order. The Cartesian grid has 19 azimuths and five elevations. Use 380 '
        'complex values per run. Each sample counts, including every cross-polarized null.','',
        f'Linux x64 on {cpu} under a four-core quota. Fresh processes with the thread counts '
        'given below. Low-priority volume sweeps and development tests shared the host. MiB gives peak RSS. '
        'Use one joint reference peak per frequency. Band extends through −40 dB. '
        'ΔF is maximum absolute complex difference divided by that reference peak.','',
        '## Independent controls','',
        'One thread. Wall time covers both control resolutions. For the annulus it sums '
        'the two separate runs and excludes grid export. '
        'Use the finer control for scoring. Changes from the lower order indicate sensitivity. '
        'They do not bound the true error.','',
        '* Tilt the open recess, impedance flare, resistive sloping sheet and dielectric annulus '
        'and displace the origin. GHOST uses 16 then 32 meridian panels per requested segment. '
        'Rotate its diagonal monostatic matrix on both electric polarization indices. Multiply '
        'by the two-way translation phase. The CAD input has 80 polygon sides.',
        '* Form an oblique cluster of three unequal spheres. Perfect uses PEC throughout. '
        'Resins combines two lossy magnetic dielectrics with one PEC. Walls combines two '
        'impedances with one PEC. Use independent vector spherical waves, degrees 8 then 11. '
        'Increase the translation quadrature and reverse the ordering. Bi uses a fixed '
        'transmitter at 133.625° azimuth and −33.25° elevation. Mono changes the transmitter '
        'with the receiver. The analytical control uses round spheres. The CAD input is faceted.','',
        '| Test | GHz | Method | s | MiB | Band | ≤1 dB | >3 | Max dB | Weak | >3 | Weak dB | ΔF |',
        '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    warnings = []
    if alternate:
        methods['annulus'] = 'Müller'
        original = next(r for r in data['blind_control'] if r['name']=='annulus')
        warnings.append(f"* GHOST refused the annulus after {original['seconds']:.2f} s, "
                        f"{original['peak_MiB']:.1f} MiB. {original['reason']}")
        lines.insert(-3,'* Keep the annulus hole. Use the [independent Müller reference]'
                     '(ANNULUS.md) after the GHOST refusal. The fitted rings are a separate '
                     'test of that reference.')
    for name,r in refs.items():
        if r['case']=='no_control':
            warnings.append(f"* {name} control refused after {r['seconds']:.2f} s, {r['peak_MiB']:.1f} MiB. {r['reason']}")
            continue
        lines.append(f"| {name} | {r['ghz']:g} | {methods[name]} | {r['seconds']:.2f} | "
                     f"{r['peak_MiB']:.1f} | {bands(*pair(r),r)} |")
    if not only:
        lines += ['','## Complete verification runs','',
            'Four native and BLAS threads. Standard resolution with verification. '
            'Time includes remeshing, solving both grids, diagnostics and control comparison. '
            'The relative residual applies to the finer linear solve.','',
            '| Case | Coarse | Fine | s | MiB | Residual | Alerts |',
            '|:---|---:|---:|---:|---:|---:|---:|']
        rows = data['blind_test']
        for r in rows:
            name = r['name']
            if r['case']=='refused':
                warnings.append(f"* {name} refused after {r['seconds']:.2f} s, {r['peak_MiB']:.1f} MiB. {r['reason']}")
                continue
            d = r['details']
            lines.append(f"| {name} | {d['coarser']['dof']:,} | {d['dof']:,} | {r['seconds']:.2f} | "
                         f"{r['peak_MiB']:.1f} | {d['relative_residual']:.4g} | {len(d['alerts'])} |")
            warnings += [f"* {name}. {a}" for a in d['alerts']]
        with (ROOT/'blind_fields.csv').open('w',newline='',encoding='ascii') as f:
            values,angles,flags = collect(rows,refs,csv.writer(f,lineterminator='\n'))
        lines += ['','## Magnitudes against controls','',
            'Gate is the result of `Result.require_agreement`, independently checked from '
            'the [archived fields and sample scores](blind_fields.csv). It tests all magnitudes '
            'against the 3 dB limit and requires 99% within 1 dB through the floor.','',
            '| Test | Band | ≤1 dB | >3 | Max dB | Weak | >3 | Weak dB | ΔF | Gate |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|:---|',*values,'',
            '## Phase and sensitivity','',
            'Cross m is maximum reference cross-polarized amplitude. Phase is the largest '
            'absolute circular difference. Quiet >3 counts misses without the original '
            'local pointwise magnitude or complex warning. Sensitive counts misses '
            'where the control itself varied by over 1 dB.','',
            '| Test | Cross m | Phase ° | Weak phase ° | Quiet >3 | Weak quiet >3 | Sensitive |',
            '|:---|---:|---:|---:|---:|---:|---:|',*angles,'',
            '| Band | Samples | ≤1 dB | >3 | Flags | Flags ≤1 dB | Quiet >3 | Max quiet dB | Max dB |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|',*flags]
    lines += ['','## Warnings and refusals','',*(warnings or ['None.']),'','## Reproduce','',
              'Control generation needs GHOST in the parent checkout. The report checks the raw '
              'records in '+', '.join(f'[{v}]({v}.jsonl)' for v in groups)+'.','',
              '~~~bash','for_tests="'+' '.join(labels())+'"']
    for k in groups:
        if k=='blind_control' and alternate:
            lines += ['python -m checks.annulus_report --install --coarse '
                      +' --fine '.join(refs['annulus']['levels'])
                      +' results/annulus_base.jsonl results/annulus_extra.jsonl results/annulus_trace.jsonl']
        t = data[k][0]['threads']
        lines += [f'export OPENBLAS_NUM_THREADS={t} OMP_NUM_THREADS={t} MKL_NUM_THREADS={t}',
                  'for q in $for_tests; do python -m checks.blind "$q" '+k.split('_')[1]+' || exit; done >results/'+k+'.jsonl']
    lines += ['python -m checks.blind_report'+(' --controls' if only else ''),'~~~','']
    (ROOT/'BLIND.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--controls',action='store_true')
    write(p.parse_args().controls)
