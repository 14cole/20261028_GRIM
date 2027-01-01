"""Score local sizing against a dense control on the input triangles."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from .displacement_report import CSV
from .geometry_cut import AZ,EL,RAD,REF,TREATMENT,CASES,LEVELS,GHZ
from .rocket_report import read
from .metrics import score


ROOT = Path('results')
FIELDS = ROOT/'geometry_fields.csv'
MISSES = ROOT/'geometry_misses.csv'
POLS = ('VV','HH','VH','HV')


def tag(r):
    return '-'.join([r['name'],r['mode'],r['choice']])


def collect(rows):
    with FIELDS.open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['run','az_deg','el_deg']+[p+'_'+k+'_m' for p in POLS for k in ('real','imag')])
        for r in rows:
            if r['case']=='refused':
                continue
            a = np.ascontiguousarray(np.load(r['save'],allow_pickle=False))
            assert a.dtype==complex and a.shape==(len(AZ)*len(EL),4)
            for j,x in enumerate(a):
                w.writerow([tag(r),AZ[j//len(EL)],EL[j%len(EL)],*x.view(float)])


def restore(paths):
    values = {}
    for path in paths:
        with path.open(encoding='ascii') as f:
            reader = csv.reader(f)
            next(reader)
            for k,az,el,*v in reader:
                dst = values.setdefault(k,[])
                assert float(az)==AZ[len(dst)//len(EL)] and float(el)==EL[len(dst)%len(EL)]
                dst.append([float(x) for x in v])
    fields = {k:np.asarray(x).view(complex) for k,x in values.items()}
    assert all(v.shape==(len(AZ)*len(EL),4) and np.isfinite(v).all() for v in fields.values())
    return fields


def write(store):
    rows = read(ROOT/'geometry_cut.jsonl')
    if store:
        collect(rows)
    old = {r['name']+'-'+r['mode']:r for r in read(ROOT/'displacement.jsonl') if r['name'] in CASES}
    new = {tag(r):r for r in rows}
    data = restore([ROOT/CSV,FIELDS])
    assert len(old)==len(CASES)*len(LEVELS)
    assert len(new)==len(rows)==len(CASES)*(1+len(RAD)*len(TREATMENT))
    cpu, = {r['cpu'] for r in rows}
    assert all((r['cpu'],r['system'],r['threads'],r['ghz'])==(cpu,'linux',4,GHZ) for r in [*rows,*old.values()])
    lines = ['# How much does local geometry control change the field?','',
        f'Linux x64 on {cpu}, four-core quota, four native and BLAS workers. Each '
        'calculation uses a fresh process. Time includes all requested remeshes, '
        'the solve, field checks and saving the test array. MiB is process peak RSS. '
        'Each run uses the same four [test surfaces](GEOMETRY.md), a 2 GHz wave and '
        'all four polarizations at 120 azimuths by three elevations.','',
        '## Direct control on each original sheet','',
        'Use all 8,000 original triangles with no movement or simplification. Solve '
        'the resistive electric field equation with the fine quadrature, double '
        'precision LU and no symmetry decomposition. The control still has finite '
        'current and quadrature errors. No physical truth is available. The two '
        'rightmost columns are maximum relative linear residual and largest '
        'cross-channel reciprocity discrepancy divided by the peak amplitude.','',
        '| Case | Currents | s | MiB | Residual | Reciprocity |',
        '|:---|---:|---:|---:|---:|---:|']
    for n in CASES:
        r = new[n+'-input-local']
        d = r['details']
        lines.append(f"| {n} | {d['dof']:,} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | "
                     f"{d['relative_residual']:.4g} | {r['reciprocity']:.4g} |")
    lines += ['','## Cost and accuracy by starting grid','',
        'Base uses the [archived unmodified meshes](displacement_fields.csv). '
        'Local requests the sampled geometry limit in radians, with the ordinary '
        'motion limit on local fitting. Pin additionally preserves original vertices '
        'at chosen sites and suppresses fitting there. It is an isolated experiment. '
        'The final column is the largest complex difference relative to the peak of '
        'the input-triangle calculation. Use a −40 dB cutoff relative to that same '
        'peak. See [retained fields](geometry_fields.csv) and [every change above '
        '1 dB](geometry_misses.csv).','',
        '| Shape | Grid | Policy | Target | Final rad | Passes | Currents | s | MiB | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF |',
        '|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    notes = []
    history = []
    with MISSES.open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['run','az_deg','el_deg','pol','signed_dB','weak','delta_m'])
        for name in CASES:
            ref = data[name+'-input-local']
            peak = abs(ref).max()
            for mode in LEVELS:
                for choice in (['base',*TREATMENT] if mode in RAD else ['base']):
                    key = f'{name}-{mode}'
                    if choice!='base':
                        key += '-'+choice
                    r = (old if choice=='base' else new)[key]
                    target = '–' if choice=='base' else RAD[mode]
                    start = f"| {name} | {mode} | {choice} | {target} |"
                    cost = f"| {r['seconds']:.2f} | {r['peak_MiB']:.1f} |"
                    if r['case']=='refused':
                        lines.append(start+' – | – | refused '+cost+' – |'*8)
                        notes.append(f"* {key} — {r['reason']}")
                        continue
                    d = r if choice=='base' else r['details']
                    g = r['extended'] if choice=='base' else d['geometry_change']
                    rec = g.get('refinement',{}).get('passes',[g])
                    a = data[key]
                    q = score(a,ref)
                    if choice!='base':
                        for k,v in q.items():
                            np.testing.assert_allclose(v,r[k],rtol=1.e-11,atol=1.e-11)
                        assert g['max_rad']<=target
                        history.append(f"| {key} | "+' → '.join(f"{x['max_rad']:.5f}" for x in rec)+
                                       ' | '+' → '.join(str(x['triangles']) for x in rec)+' |')
                    notes.extend(f'* {key} — {u}' for u in d['alerts'])
                    lines.append(start+f" {g['max_rad']:.5f} | {len(rec)} | {d['dof']:,} "+cost+
                                 f" {q['above_floor']} | {q['pct_1dB']:.2f}% | {q['over_3dB']} | "
                                 f"{q['worst_dB']:.4f} | {ref.size-q['above_floor']} | {q['weak_over_3dB']} | "
                                 f"{q['weak_worst_dB']:.4f} | {q['relative_complex_peak']:.4g} |")
                    delta = 20*np.log10(np.maximum(abs(a)/peak,1.e-15)/np.maximum(abs(ref)/peak,1.e-15))
                    for i,j in np.argwhere(abs(delta)>1.):
                        w.writerow([key,AZ[i//len(EL)],EL[i%len(EL)],POLS[j],delta[i,j],
                                    int(abs(ref[i,j])<peak*.01),abs(a[i,j]-ref[i,j])])
    lines += ['','## Every accepted mesh sequence','',
              '| Run | Maximum sampled error in radians | Triangle count |','|:---|:---|:---|',
              *history,'','## Alerts and refusals','',*(notes or ['None.']),'',
              '## Repeat in tools/FULL_WAVE','',
              'Rebuild [GEOMETRY](GEOMETRY.md) with the full suite first. Omit `--collect` '
              'on the last command to check only the retained records.','',
              '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4','(',
              'for name in bump beads crease seam; do',
              '  python -m checks.geometry_cut "$name" input || exit',
              '  for mode in light survey standard; do',
              '    for choice in local pin; do',
              '      python -m checks.geometry_cut "$name" "$mode" --choice "$choice" || exit',
              '    done','  done','done',') >results/geometry_cut.jsonl','python -m checks.geometry_report --collect',
              '~~~','']
    (ROOT/'LOCAL.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    write(p.parse_args().collect)
