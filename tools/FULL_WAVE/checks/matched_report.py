"""Audit both co-polarized channels of all matched finned-body runs."""
import argparse
import csv
from pathlib import Path

import numpy as np
from .rocket_report import read
from .rocket_suite import detail


ROOT = Path('results')
ARCHIVE = ROOT/'matched_fields.csv'
FACTORS = ['baseline','standard','fins','axial','survey']
LABEL = dict(baseline='External dense',standard='Standard',axial='Fins axial',
             fins='Fins auto',survey='Survey',reference='Control')


def save(fields):
    with ARCHIVE.open('w',encoding='ascii',newline='') as out:
        w = csv.writer(out,lineterminator='\n')
        w.writerow(['GHz','method','az_deg','vv_real_m','vv_imag_m','hh_real_m','hh_imag_m',
                    'cross_1_real_m','cross_1_imag_m','cross_2_real_m','cross_2_imag_m'])
        for (g,method),path in fields.items():
            a = np.ascontiguousarray(np.load(path))
            assert a.shape==(360,3 if method=='baseline' else 4)
            assert a.dtype==np.complex128 and np.isfinite(a).all()
            for i,row in enumerate(a.view(float)):
                w.writerow([g,method,i,*row,*(['',''] if method=='baseline' else [])])


def restore():
    fields = {}
    with ARCHIVE.open(encoding='ascii') as f:
        r = csv.reader(f)
        next(r)
        for ghz,method,az,*z in r:
            rows = fields.setdefault((float(ghz),method),[])
            assert len(rows)==int(az)
            rows.append([float(v) for v in z if v])
    for key,data in fields.items():
        a = np.array(data).view(complex)
        assert a.shape==(360,3 if key[1]=='baseline' else 4) and np.isfinite(a).all()
        fields[key] = a
    return fields


def check(fields,records):
    scores = {}
    with (ROOT/'matched_misses.csv').open('w',encoding='ascii',newline='') as out:
        w = csv.writer(out,lineterminator='\n')
        w.writerow(['GHz','method','az_deg','polarization','control_dB_below_peak',
                    'test_minus_control_dB','weak','abs_field_error_m'])
        for key,r in records.items():
            if r['case']=='refused':
                continue
            g,method = key
            x,y = fields[key][:,:2],fields[g,'reference'][:,:2]
            s = scores[key] = detail(x,y)
            for label in ('above_floor','pct_1dB','over_3dB','weak_over_3dB','weak_worst_dB','worst_dB',
                          'relative_complex_peak'):
                np.testing.assert_allclose(r[label],s[label],rtol=1.e-12,atol=1.e-12)
            peak = abs(y).max()
            delta = 20*np.log10(np.maximum(abs(x),peak*1.e-15)/np.maximum(abs(y),peak*1.e-15))
            below = -20*np.log10(np.maximum(abs(y)/peak,1.e-15))
            for i,j in np.argwhere(abs(delta)>1):
                w.writerow([g,method,i,['VV','HH'][j],f'{below[i,j]:.7f}',f'{delta[i,j]:.7f}',
                            int(below[i,j]>40),f'{abs(x[i,j]-y[i,j]):.8g}'])
    return scores


def comparable(a,b):
    return a['pct_1dB']>=b['pct_1dB'] and all(a[k]<=b[k] for k in
        ('worst_dB','over_3dB','weak_worst_dB','weak_over_3dB','relative_complex_peak'))


def write(files,collect):
    records = {}
    paths = {}
    for name in files:
        for r in read(name):
            g = r['ghz']
            key = (g,r['method'])
            assert key not in records
            records[key] = r
            if r['case']!='refused':
                assert paths.setdefault((g,'reference'),r['reference'])==r['reference']
                paths[key] = r['save']
    if collect:
        save(paths)
    fields = restore()
    scores = check(fields,records)
    first = next(iter(records.values()))
    cpu = first['cpu']
    frequencies = sorted(set(g for g,_ in records))
    rev = records[frequencies[0],'baseline']['rev']
    out = ['# Isolated comparison on the finned body','',
           f"Linux x64, {cpu}, four-core quota, four native and BLAS threads. Launch "
           'each job in a fresh process and run only one solver at a time. Wall seconds '
           'include remeshing, assembly, factorization and field evaluation. Exclude imports, '
           'loading the test mesh and writing the comparison arrays. Peak memory is process '
           'RSS in MiB. Both harnesses include their final error calculation in the '
           'wall time. The comparison uses the 100 inch GRIM assembly rocket, 360 azimuths '
           'at zero elevation. The two solvers choose their own meshes. The external dense '
           f'solver uses its default sizing at `{rev}`. Fins uses `fin_refine` with each '
           'listed algorithm. Standard uses the defaults at `adbd234`, before any automatic '
           'rim refinement. The original automatic choice of factor depended on available '
           'RAM. The harness now pins the historical factors for repeatability.','',
           '**Physical error remains unknown.** Use the smaller edge control from '
           '[EDGES.md](EDGES.md) at 1.5 GHz, and the fine [common controls](ROCKET.md) at '
           '3 and 4 GHz. Their own errors may be correlated with the solver. The fin settings '
           'were informed by this body. Score each VV and HH value separately. Split weak '
           'samples below −40 dB relative to the joint reference peak at this frequency. '
           'The true in-plane cross channels vanish by symmetry. Retain the [raw complex '
           'fields](matched_fields.csv) and [all co-polar changes above 1 dB](matched_misses.csv), '
           'including weak values. The last two pairs of CSV columns are VH and HV for '
           'FULL_WAVE. The external solver supplies a single cross channel.','',
           'Show a speed ratio only for a run at least as accurate as the baseline on all '
           'five magnitude criteria and the peak-normalized complex error. The magnitude '
           'criteria are the percentage through the floor within 1 dB, '
           'the count over 3 dB and the worst change, with the last two also evaluated below '
           'the floor. A dash indicates a failed criterion. The complex error column also '
           'includes phase. ΔF is the largest complex difference divided by the reference '
           'peak. A better maximum does not imply a better value at every individual angle.','',
           '| GHz | Method | Unknowns | Wall s | MiB | Speed ratio | Through floor | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak |',
           '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    order = [(g,m) for g in frequencies for m in FACTORS if (g,m) in records]
    for key in order:
        g,method = key
        r = records[key]
        assert r['cpu']==cpu and r['threads']==4
        if key not in scores:
            continue
        d,s = r.get('details',r),scores[key]
        baseline = (g,'baseline')
        ratio = records[baseline]['seconds']/r['seconds']
        text = f'{ratio:.2f}×' if comparable(s,scores[baseline]) else '–'
        out.append(f"| {g:g} | {LABEL[method]} | {d['dof']:,} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} "
                   f"| {text} | {s['above_floor']} | {s['pct_1dB']:.2f}% | {s['over_3dB']} | "
                   f"{s['worst_dB']:.4f} | {s['looks']-s['above_floor']} | {s['weak_over_3dB']} | "
                   f"{s['weak_worst_dB']:.4f} | {s['relative_complex_peak']:.4g} |")
    out.extend(['','## Where the time went','',
         'All entries are wall seconds for portions of the runs above, with the same '
         'hardware, process peaks and error measurements. Fill means direct integration '
         'in FULL_WAVE. Reduce and compress also includes range interpolation and early '
         'merges. Solve and fields includes excitation, selection, expansion, radiation '
         'and residual checks. The external solver exposes a combined fields stage. '
         'Other includes setup, monitoring and any timing overlap.','',
         '| GHz | Method | Mesh | Fill | Reduce and compress | Factor | Solve and fields | Other |',
         '|---:|:---|---:|---:|---:|---:|---:|---:|'])
    for key in order:
        if key not in scores:
            continue
        g,m = key
        r = records[key]
        if r['case']=='baseline':
            parts = [r['mesh_s'],r['fill_s'],0.,r['factor_s'],r['fields_s']]
        else:
            d = r['details']
            t = d['times']
            def portion(keys):
                return sum(t.get(k,0.) for k in keys.split())
            parts = [d['mesh_seconds'],t['assembly'],
                     portion('reduction compression interpolation early_merge'),t['factor'],
                     portion('excitation projection selection expansion solve far_field residual')]
        parts.append(r['seconds']-sum(parts))
        out.append(f"| {g:g} | {LABEL[m]} | "+' | '.join(f'{v:.2f}' for v in parts)+' |')
    out.extend(['','## Diagnostics and worst locations','',
         'The maximum interior field is normalized to the incident field. The compressed '
         'methods evaluate residuals on a signed projection. The dense solver checks the '
         'uncompressed matrix. The external harness records neither diagnostic.','',
         '| GHz | Method | Algorithm | Worst through floor | Weak worst | Cross leak m | Residual | Interior | Alerts |',
         '|---:|:---|:---|:---|:---|---:|---:|---:|:---|'])
    for key in order:
        g,m = key
        r = records[key]
        if key not in scores:
            out.append(f"| {g:g} | {LABEL[m]} | refused | – | – | – | – | – | {r['reason']} |")
            continue
        d,s = r.get('details',{}),scores[key]
        x,y = fields[key][:,:2],fields[g,'reference'][:,:2]
        cross = float(abs(fields[key][:,2:]).max())
        weak = abs(y)<abs(y).max()*.01
        location = '–'
        if weak.any():
            delta = abs(20*np.log10(np.maximum(abs(x),1.e-100)/np.maximum(abs(y),1.e-100)))
            i,j = np.unravel_index(np.where(weak,delta,-1).argmax(),weak.shape)
            location = f"{i}° {['VV','HH'][j]}"
        residual = f"{d['relative_residual']:.4g}" if d else '–'
        internal = f"{d['interior']['max_field']:.4g}" if 'interior' in d else '–'
        out.append(f"| {g:g} | {LABEL[m]} | {d.get('algorithm','external')} | "
                   f"{s['worst_az']}° {s['channel']} | {location} | {cross:.4g} | {residual} | {internal} | "
                   f"{' / '.join(d.get('alerts',[])) or '–'} |")
    out.extend(['','## Reproduce from tools/FULL_WAVE','',
           'Use the pinned external source as in [METHOD.md](../METHOD.md). The controls '
           'are generated before timing the comparison. Use Bash. With the archived fields '
           'and the JSON lines files, run the last command without `--collect` to rescore '
           'without the external dependency or any solver run.','',
           '```bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
           'python -m checks.rocket_suite run ref --ghz 3 4 --reference none >scratch/matched-ref.jsonl',
           "OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m checks.edge_trial control --reference '' >scratch/matched-edge.jsonl"])
    for filename in files:
        data = read(filename)
        gs = list(dict.fromkeys(f"{r['ghz']:g}" for r in data))
        ms = list(dict.fromkeys(r['method'] for r in data))
        out.append(f"python -m checks.matched --ghz {' '.join(gs)} --methods {' '.join(ms)} >{filename}")
    out.extend(['python -m checks.matched_report --collect '+' '.join(files),'```',''])
    (ROOT/'MATCHED.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('files',nargs='*',default=['results/matched.jsonl'])
    p.add_argument('--collect',action='store_true')
    args = p.parse_args()
    write(args.files,args.collect)
