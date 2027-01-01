"""Compare assembled surface layers with uncondensed prism loads after remeshing."""
import csv
import json
from pathlib import Path

import numpy as np

from .metrics import score
from .rocket_report import read


ROOT = Path('results')
GROUPS = {'prism_sweeps':18,'prism_rocket':6,'prism_plans':9}


def key(r):
    name = r['name']+f"-{r['ghz']:g}"
    mesh = str(r['free']) if r['free'] is not None else str(r['options'].get('minimum',r['quality']))
    method = 's' if not r['depth'] else 'w'+str(r['depth'])
    return f'{name}-{mesh}-{method}'


def scores(r):
    x = np.array(r['values'],float).view(complex)
    assert x.shape==(len(r['az'])*len(r['el']),4) and np.isfinite(x).all()
    for tag,value in r['controls'].items():
        y = np.array(value,float).view(complex)
        v = score(x[:,:2],y)
        for k,s in v.items():
            np.testing.assert_allclose(s,r['scores'][tag][k],atol=1.e-11)
        yield tag,y,v
    if r['depth']:
        attempts = 1+int(r['details'].get('angular',{}).get('fallback',False))
        assert len(r['prisms'])==attempts
        for d in r['prisms']:
            assert d['dof']==r['details']['dof']
            assert d['min_det']>0.


def command(r):
    cmd = f"python -m checks.prism_sweeps {r['name']} {r['quality']} {r['depth']} --ghz {r['ghz']:g}"
    if r['plan']:
        cmd += ' --plan'
    if r['name']=='rocket' and not r['legacy']:
        cmd += ' --stable'
    if r['free'] is not None:
        cmd += f" --free {r['free']:g}"
    return cmd+" --options '"+json.dumps(r['options'],separators=(',',':'))+"'"


def report():
    records = {k:read(ROOT/(k+'.jsonl')) for k in GROUPS}
    assert {k:len(a) for k,a in records.items()}==GROUPS
    rows = sum(records.values(),[])
    assert len({key(r) for r in rows})==len(rows)
    cpu, = {r['cpu'] for r in rows}
    assert all(r['system']=='linux' and r['threads']==4 for r in rows)
    lines = ['# Keeping the transverse edges in the system','',
        f'Linux x64, {cpu}, four BLAS and native workers on a four-core quota. '
        'One process per job. Wall time includes remeshing through the field result '
        'or preflight stop. MiB is peak process RSS. Short checks and development '
        'jobs share this host.','',
        '## What changed','',
        'Use the ordinary matched coating mesher. Inside the layer discretize '
        'Maxwell’s equations with the same edge elements as the [prism experiment](PRISMS.md). '
        'Keep private edges in the unknown vector and add their sparse terms to '
        'the free-space operator. Split this entire system into symmetry sectors '
        'and apply the symmetric direct or compressed solver. The solve includes '
        'all vertical electric coefficients. Only the outer boundary radiates. '
        'No change of material or replacement by a single impedance.','',
        '* **s** denotes the homogeneous transmission formulation on all interfaces. '
        '**w1** and **w2** use one and two prism intervals through the physical layer. '
        'A mesh label of 150 is a survey with that minimum resolution parameter. '
        'A decimal mesh label is experimental tangential spacing in *air* wavelengths. '
        'This last trial does not resolve all possible guided waves. '
        'It retains the same material in the bilinear form and checks the same size '
        'and memory limits.',
        '* **can** uses the [GHOST can](MERIDIANS.md), with a 96-sided bare substrate. '
        '**sphere** uses the exact thin case from [the layer tests](PRISMS.md). '
        'The input sphere is an inscribed triangulation. The sphere samples a Cartesian '
        'product of azimuth and elevation. Score both VV and HH independently. The '
        'references have smooth circumferences.',
        '* **rocket** uses the [2 mm magnetic dielectric](MESH_LAYER.md) and allows the '
        'same long pointed miter. Accepting a long miter is a geometry decision. '
        'It is not a physical measurement. At 1.5 GHz the old ordering matches that '
        'study. Survey denotes its cap1.85 run, standard and closer its two smaller '
        'nominal spacings. None establishes the actual coating shape. Plans for larger '
        'models use the released ordering.','',
        '## Resource use and diagnostics','',
        'The private edges contribute to the total unknown count. Boundary-only runs '
        'set these to zero. Interior denotes maximum interior field relative to incident '
        'amplitude at the continuation probes, where enabled. The setup and total time '
        'include a repeat for a failed angular interpolation check. See the last section.','',
        '| Job | Unknowns | Private | s | MiB | Prism setup s | Sparse entries | Residual | Interior | Cross m |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    warnings = []
    for r in rows:
        k = key(r)
        if r['case']=='refused':
            warnings.append(f"* {k} refused in {r['seconds']:.2f} s, {r['peak_MiB']:.1f} MiB. {r['reason']}")
            continue
        d = r['details']
        warnings.extend(f"* {k}. {s}" for s in d['alerts'])
        if r['case']=='plan':
            continue
        p = r['prisms'][-1] if r['prisms'] else {}
        setup = sum(v['setup_s'] for v in r['prisms'])
        if d.get('angular',{}).get('fallback',False):
            warnings.append(f"* {k} repeated the solve on the requested grid after spending "
                            f"{d['angular']['attempt_s']:.2f} s on an angular trial.")
        peak = d.get('interior',{}).get('max_field')
        show = '—' if peak is None else f'{peak:.5g}'
        lines.append(f"| {k} | {d['dof']:,} | {p.get('private',0):,} | {r['elapsed']:.2f} | "
                     f"{r['peak_MiB']:.1f} | {setup:.3f} | {p.get('load_nnz',0):,} | "
                     f"{d['relative_residual']:.4g} | {show} | {r['cross_m']:.3g} |")
    lines += ['','## Every co-polar sample','',
        'The first 40 dB of each reference form the main group. [All exceptions over 1 dB]'
        '(sparse_prism_misses.csv). Full complex arrays, inputs, control fields and timings '
        'are in the raw files linked below.','',
        '| Job | Control | Main | Within 1 dB | >3 dB | Worst dB | Weak | Weak >3 dB | Weak worst dB | ΔF / peak |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'sparse_prism_misses.csv').open('w',encoding='ascii',newline='') as fp:
        w = csv.writer(fp,lineterminator='\n')
        w.writerow(['run','control','az_deg','el_deg','channel','signed_dB','weak','error_m'])
        for r in rows:
            if r['case']!='sweep':
                continue
            x = np.array(r['values'],float).view(complex)[:,:2]
            for tag,y,v in scores(r):
                lines.append(f"| {key(r)} | {tag} | {v['above_floor']} | {v['pct_1dB']:.2f}% | "
                             f"{v['over_3dB']} | {v['worst_dB']:.4f} | {v['looks']-v['above_floor']} | "
                             f"{v['weak_over_3dB']} | {v['weak_worst_dB']:.4f} | "
                             f"{v['relative_complex_peak']:.5g} |")
                e = 20.*np.log10(abs(x/y))
                for i,j in np.argwhere(abs(e)>1.):
                    a,b = divmod(i,len(r['el']))
                    w.writerow([key(r),tag,r['az'][a],r['el'][b],('VV','HH')[j],e[i,j],
                                int(abs(y[i,j])<.01*abs(y).max()),abs(x[i,j]-y[i,j])])
    lines += ['','## Does the prism sequence move closer to the transmission sequence?','',
        'Use the standard one-interval finned calculation as a second comparator. Its own row '
        'against the finer transmission control appears above. Agreement between two prism '
        'calculations can conceal a common error. Compare on identical directions.','',
        '| Job | Standard prism | Within 1 dB | >3 | Worst dB | Weak >3 | Weak dB | ΔF / peak |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|']
    runs = [r for r in records['prism_rocket'] if r['case']=='sweep']
    ref, = [r for r in runs if r['quality']=='standard']
    y = np.asarray(ref['values']).view(complex)[:,:2]
    for r in runs:
        if r is ref:
            continue
        assert r['az']==ref['az'] and r['el']==ref['el']
        v = score(np.asarray(r['values']).view(complex)[:,:2],y)
        lines += [f"| {key(r)} | {key(ref)} | {v['pct_1dB']:.3f}% | {v['over_3dB']} | "
                  f"{v['worst_dB']:.4f} | {v['weak_over_3dB']} | {v['weak_worst_dB']:.4f} | "
                  f"{v['relative_complex_peak']:.5g} |"]
    lines += ['','## Larger system preflights','',
        'Measured plan time and peak RSS. These runs have no field result. '
        'The remaining columns are forecasts and are especially uncertain on this new '
        'sparse load. In particular some exterior projections see only zero columns.','',
        '| Job | Plan s | MiB | Unknowns | Estimate s | RAM GB | Budget GB | Scratch GB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|']
    for r in records['prism_plans']:
        if r['case']=='plan':
            d = r['details']
            lines.append(f"| {key(r)} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | {d['dof']:,} | "
                         f"{d['estimated_seconds']:.1f} | {d['estimated_bytes']/1.e9:.3f} | "
                         f"{d['budget_bytes']/1.e9:.3f} | {d['estimated_disk_bytes']/1.e9:.3f} |")
    lines += ['','## Warnings and refusals','',*warnings,'','## Reproduce','',
              'Raw inputs '+', '.join(f'[{s}]({s}.jsonl)' for s in GROUPS)+'. '
              'The last command rescores these files offline.','',
              '~~~bash','python -m checks.ghost_compare layer --prepare',
              'export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4']
    for label,group in records.items():
        lines += ['(']+['  '+command(r)+' || exit' for r in group]+[') >results/'+label+'.jsonl']
    lines += ['python -m checks.prism_sweep_report','~~~','']
    (ROOT/'SPARSE_PRISMS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    report()
