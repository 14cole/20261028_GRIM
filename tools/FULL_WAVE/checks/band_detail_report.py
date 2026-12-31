"""Replay the two largest changes of the coarse mesh sizing experiment."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import json
import numpy as np

from fullwave.refinement import compare_samples,MAIN,WEAK
from .band_detail import cut,CASES,SCALES,physical
from .rocket_report import read


ROOT = Path('results')
ORDER = ['shared','survey','probes','check','screen','standard','fine','edge',
         'external','external55','external30']


def audit(records,source,targets):
    """Keep refinement flags for each co-polar exception. Use all fields for the threshold."""
    _,az,_,_ = physical(source['name'],source['count'])
    with (ROOT/'band_flags.jsonl').open('w',encoding='utf8') as f:
        for n,z in enumerate(targets):
            first,finer = (np.load(records[n,k]['save']) for k in ('survey','check'))
            s = compare_samples(finer,first)
            np.testing.assert_allclose(s.db,np.load(f'scratch/band-change-{n}.npy'),atol=1.e-6,rtol=1.e-6)
            magnitude = abs(s.db)>np.where(s.main,1.,3.)
            coherent = s.relative>np.where(s.main,MAIN,WEAK)
            for kind in ('survey','check'):
                row = dict(trial=n,method=kind,ghz=z['ghz'],samples=2*len(az),
                           magnitude=int(magnitude[:,:2].sum()),coherent=int(coherent[:,:2].sum()),
                           misses=[])
                for a,c,db,weak in records[n,kind]['misses']:
                    i, = np.flatnonzero(az==a)
                    p = (i,['VV','HH'].index(c))
                    row['misses'].append([a,c,float(s.db[p]),float(s.relative[p]),
                                          bool(magnitude[p]),bool(coherent[p])])
                print(json.dumps(row,allow_nan=False),file=f)


def write(files,collect=False):
    data = [r for path in files for r in read(path)]
    source,freq,targets = cut()
    assert all(r['threads']==4 and r['cpu']==source['cpu'] for r in data)
    records = {(r['trial'],r['method']):r for r in data if r['case']=='band_detail'}
    if collect:
        audit(records,source,targets)
    flags = {(r['trial'],r['method']):r for r in read(ROOT/'band_flags.jsonl')}
    refs = {r['details']['revision'] for r in data if r['case']=='band_detail' and r['method'] in SCALES}
    assert len(refs)==1
    out = ['# How far two survey meshes missed a weak return','',
        'Take the largest magnitude change through the −40 dB floor and the largest '
        'below it in the varying sweep from [the frequency study](SPECTRUM.md). '
        'The two original solutions used the same settings except for the '
        'frequency used to size the mesh. Compare both against a substantially '
        'finer direct control. These samples were selected after seeing the '
        'changes. They measure individual failures and cannot estimate their prevalence. '
        '**None of the controls is physical truth.**','',
        f"Linux x64 on {source['cpu']}, four-core quota, four BLAS and native threads. "
        'Each single-frequency test uses a fresh process. Wall seconds include the mesh, '
        'all 1,080 azimuths at 16° elevation and all field components. Exclude '
        'the file read and scoring. MiB gives peak process RSS including those steps. '
        'Use both co-polar channels to compare with the external solver. '
        f"The shared row reuses the saved direct 48-frequency grid ({source['wall_s']:.2f} s, "
        f"{source['peak_MiB']:.1f} MiB). No additional solve was timed. The external "
        f"implementation is pinned to `{next(iter(refs))}`. See [the setup](../METHOD.md#reproducing-the-comparison).",
        '','## Resolution and signs','',
        'Shared uses the mesh at 0.93 GHz throughout. Survey remeshes at the '
        'physical frequency. Both use a deliberately reduced minimum of 110. '
        'Probes adds 64 interior points in total and the full-polarization lossless '
        'power test. Check repeats survey with verification and returns its finer '
        'grid. Screen uses the original survey defaults. Standard and fine use their '
        'respective defaults with dense factors and direct directions. Edge uses fine '
        'quadrature, a minimum of 7,900 currents and 0.015 magnetic share. External '
        'uses its own mesh. The numeric suffix is the percent of its original target '
        'length. ΔdB and phase are the candidate minus fine. Split the full cut '
        'using the fine control peak at the actual frequency. Reclassification '
        'across the floor is possible.','',
        'All signed co-polar [changes over 3 dB](band_detail_misses.csv) include '
        'the physical angle. The raw records also give the selected complex fields '
        'for all runs. Alerts below are from the original runs before the '
        'explicit warning for bulk targets coarser than survey.','']
    with (ROOT/'band_detail_misses.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['GHz','method','azimuth_deg','channel','signed_dB','weak',
                    'verification_dB','verification_relative_complex','magnitude_flag','complex_flag'])
        for n,z in enumerate(targets):
            fine = records[n,'fine']
            value = complex(*fine['value'])
            absolute = abs(value)
            out += [f"## {z['ghz']:.9f} GHz at {z['az']:.6f}° {z['channel']}",'',
                f"The fine amplitude magnitude is {absolute:.7g} m. "
                f"The original comparison was {z['signed_dB']:+.3f} dB. "
                'The two rows can each have a larger discrepancy than the change between them.','',
                '| Method | Currents | Wall s | MiB | Selected ΔdB | Phase ° | ΔF in m | Main within 1 dB | Main >3 | Main worst dB | Weak >3 | Weak worst dB | Alerts |',
                '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
            for method in ORDER:
                r = records.get((n,method))
                if r is None:
                    continue
                assert r['selected']==z
                np.testing.assert_allclose(r['selected_dB'],20*np.log10(abs(complex(*r['value'])/value)),atol=1.e-12)
                cost = '– | –' if method=='shared' else f"{r['wall_s']:.3f} | {r['peak_MiB']:.1f}"
                out.append(f"| {method} | {r['dof']:,} | {cost} | {r['selected_dB']:+.4f} | "
                    f"{r['phase_deg']:+.3f} | {r['selected_error_m']:.5g} | {r['pct_1dB']:.3f}% | "
                    f"{r['over_3dB']} | {r['worst_dB']:.4g} | {r['weak_over_3dB']} | "
                    f"{r['weak_worst_dB']:.4g} | {len(r['details']['alerts']) if method in CASES else '–'} |")
                flag = flags.get((n,method))
                if flag:
                    assert len(flag['misses'])==len(r['misses'])
                for index,(a,c,s,weak) in enumerate(r['misses']):
                    extra = ['']*4
                    if flag:
                        t,u,x,y,m,b = flag['misses'][index]
                        assert (a,c)==(t,u)
                        extra = [x,y,int(m),int(b)]
                    w.writerow([r['ghz'],method,a,c,s,int(weak),*extra])
            out.extend(['','### Internal checks','',
                '| Method | Maximum inside | RMS inside | Residual | Reciprocity / peak | Lossless violation | Selected refinement dB |',
                '|:---|---:|---:|---:|---:|---:|---:|'])
            for method in CASES:
                if (n,method) not in records:
                    continue
                d = records[n,method]['details']
                inside = d['interior']
                change = f"{d['selected_change_db']:+.4f}" if 'selected_change_db' in d else '–'
                power = f"{d['power_check']['relative_violation']:.4%}" if 'power_check' in d else '–'
                out.append(f"| {method} | {inside['max_field']:.4g} | {inside['rms_field']:.4g} | "
                    f"{d['relative_residual']:.4g} | {d['reciprocity_relative_peak']:.4g} | {power} | {change} |")
            out.extend(['','### Does verification find these misses?','',
                'Use the same comparison between check and survey to flag both runs. '
                'Count magnitude and local complex flags per co-polar sample, '
                'with the peak taken over all four channels. A miss exceeds 3 dB '
                'against the separate fine control. The lossless test above examines '
                'just the first solved direction.','',
                '| Run | Co-polar samples | Magnitude flags | Complex flags | Misses | Misses without magnitude flag | Misses with neither flag |',
                '|:---|---:|---:|---:|---:|---:|---:|'])
            for method in ('survey','check'):
                d = flags[n,method]
                misses = d['misses']
                out.append(f"| {method} | {d['samples']:,} | {d['magnitude']} | {d['coherent']} | "
                           f"{len(misses)} | {sum(not m[-2] for m in misses)} | "
                           f"{sum(not any(m[-2:]) for m in misses)} |")
            out.append('')
            for method in CASES:
                if (n,method) in records:
                    for msg in records[n,method]['details']['alerts']:
                        out.append(f"* {method} — {msg}")
            out.append('')
    for r in data:
        if r['case']=='refused':
            out.append(f"* {r['ghz']:.9g} GHz {r['method']} refused in {r['seconds']:.2f} s, "
                       f"{r['peak_MiB']:.1f} MiB. {r['reason']}")
    out += ['','## Reproduce from tools/FULL_WAVE','',
        'Use the varying direct command in SPECTRUM.md first. The shared row '
        'needs its saved fields. The final command reads only committed data.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4']
    for file in files:
        out.append('(')
        for r in read(file):
            out.append(f"  python -m checks.band_detail {r['method']} {r['trial']} || exit")
        out.append(') >'+file)
    command = 'python -m checks.band_detail_report '+' '.join(files)
    out.extend([command+' --collect',command,'~~~',''])
    (ROOT/'BAND_DETAIL.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    p.add_argument('--collect',action='store_true')
    write(**vars(p.parse_args()))
