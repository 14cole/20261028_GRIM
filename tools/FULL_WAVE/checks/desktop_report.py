"""Audit the full angle cuts and resource limits of large desktop runs."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path

import numpy as np

from .large_cases import settings
from .large_pec import collect,load
from .rocket_report import read
from .rocket_suite import detail


ROOT = Path('results')
FIELDS = 'desktop_fields.csv'
SOURCES = dict(pec=('direct','large_pec.csv','rocket_10_spill'),
               loaded=('loaded10','large_skin.csv','loaded10'))


def title(r):
    return f"{r['label']}-{r['ghz']:g}"


def command(r):
    tag = r['tag']
    kind,legacy,cfg = settings(tag)
    assert (kind,legacy)==(r['kind'],r['legacy'])
    line = f"  python -m checks.large_cases {tag} --ghz {r['ghz']:g}"
    if r['label']!=tag:
        line += f" --label {r['label']}"
    if cfg!=r['options']:
        line += " --options '"+json.dumps(r['options'],separators=(',',':'))+"'"
    return line+(' --plan' if r['plan'] else '')+' || exit'


def score(r,x,y):
    err = detail(x,y)
    for k in ['above_floor','over_3dB','weak_over_3dB','worst_dB','weak_worst_dB',
              'relative_complex_peak','pct_1dB','signed_dB']:
        if k in r:
            np.testing.assert_allclose(r[k],err[k],rtol=1.e-11,atol=1.e-11)
    return err


def cuts(lines,live,store):
    data = {title(r):r for r in live}
    assert len(data)==len(live)
    if store:
        collect(data,FIELDS)
    x = {s:load(s,FIELDS) for s in data}
    for a in x.values():
        assert a.shape==(360,4) and np.isfinite(a).all()
    # Use the historical all-row controls whether or not the other new
    # settings completed. Test against the additional mesh separately.
    comparisons = []
    for name,r in data.items():
        if r['ghz']==10 and r['kind'] in SOURCES:
            tag,filename,original = SOURCES[r['kind']]
            y = load(tag,filename)
            info = read(ROOT/(original+'.jsonl'))[0]
            assert info['model']==r['model'] and info['ghz']==r['ghz']
            comparisons.append((name,tag,x[name],y,score(r,x[name],y)))
        else:
            assert r['comparison']=='unscored'
    for finer,h in data.items():
        for s,r in data.items():
            if h['ghz']!=r['ghz'] or h['model']!=r['model']:
                continue
            if h['options'].get('bevel_ratio')!=r['options'].get('bevel_ratio'):
                continue
            if h['details']['dof']>r['details']['dof']:
                comparisons.append((s,finer,x[s],x[finer],detail(x[s],x[finer])))
    lines += ['','## Sensitivity of the complete cuts','',
             'Compare the [new fields](desktop_fields.csv) with the archived '
             '[direct PEC](LARGE_PEC.md) and [loaded10 impedance](LARGE_SKIN.md) '
             'solutions at 10 GHz. Also check any different current counts '
             'at fixed material and frequency here, using the larger count '
             'as the reference. This does not establish convergence. '
             'A smaller error against the original control can simply indicate '
             'similar meshes. Samples are all VV and HH values, with weak defined '
             'as more than 40 dB down from the joint control peak. '
             'ΔF is maximum complex error divided by that peak. The largest '
             'symmetry-plane cross leakage is in meters.']
    if not comparisons:
        lines += ['','No other cut with matching frequency and material was available.']
        return
    lines += ['','[Individual differences over 1 dB](desktop_misses.csv) include weak looks.','',
              '| Test | Compared with | Through | Within 1 | >3 | Worst dB | Look | Weak | Weak >3 | Weak worst dB | ΔF | Cross m |',
              '|:---|:---|---:|---:|---:|---:|:---|---:|---:|---:|---:|---:|']
    with (ROOT/'desktop_misses.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['test','control','az_deg','channel','control_depth_dB','signed_change_dB','weak','change_m'])
        for s,c,a,b,e in comparisons:
            peak = abs(b[:,:2]).max()
            depth = -20.*np.log10(np.maximum(abs(b[:,:2])/peak,1.e-15))
            d = depth+20.*np.log10(np.maximum(abs(a[:,:2])/peak,1.e-15))
            for i,j in np.argwhere(abs(d)>1.):
                w.writerow([s,c,i,['VV','HH'][j],depth[i,j],d[i,j],int(depth[i,j]>40),abs(a[i,j]-b[i,j])])
            lines.append(f"| {s} | {c} | {e['above_floor']} | {e['pct_1dB']:.2f}% | {e['over_3dB']} | "
                         f"{e['worst_dB']:.5g} | {e['worst_az']}° {e['channel']} | "
                         f"{e['looks']-e['above_floor']} | {e['weak_over_3dB']} | "
                         f"{e['weak_worst_dB']:.5g} | {e['relative_complex_peak']:.4g} | {abs(a[:,2:]).max():.3g} |")


def progress(lines,live):
    lines += ['','## Complete sweeps','',
          'Time includes meshing, all currents, fields and diagnostic checks. '
          'Disk is the peak scratch file, subject to the allowed cap. '
          'CPU seconds sum process time over all threads. Use elapsed wall time '
          'for comparison with an hour. Process RSS excludes the operating '
          'system file cache. The last three '
          'columns check the integrated-row projection, reciprocity relative to '
          'the peak field and the largest sampled electric field inside the target '
          'relative to incidence. These cannot bound the error in RCS.','',
          '| Run and GHz | Currents | Wall s | CPU s | × one hour | MiB | Scratch GB | Read GB | Write GB | Projection | Reciprocity | Inside |',
          '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in live:
        d = r['details']
        io = d['hierarchy']['scratch_io']
        assert io['live_bytes']==0
        assert io['peak_bytes']<=d['estimated_disk_bytes']
        lines.append(f"| {title(r)} | {d['dof']:,} | {r['seconds']:.2f} | {r['process_s']:.2f} | "
                     f"{r['seconds']/3600:.4f} | "
                     f"{r['peak_MiB']:.1f} | {io['peak_bytes']/1.e9:.3f} | {io['read_bytes']/1.e9:.3f} | "
                     f"{io['written_bytes']/1.e9:.3f} | {d['relative_residual']:.4g} | "
                     f"{d['reciprocity_relative_peak']:.4g} | {d['interior']['max_field']:.4g} |")
    lines += ['','### Selected stages in seconds','',
              'Assembly includes verification row integration. Selection, file transfers, '
              'verification projections, incident waves and some smaller stages are '
              'omitted or included in the parent stage. Disk times depend on the host.','',
              '| Run and GHz | Mesh | Assembly | Interpolation | Reduction | Compression | Early merges | Factor | Solve | Rank |',
              '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in live:
        d = r['details']
        times = ['assembly','interpolation','reduction','compression','early_merge','factor','solve']
        values = ' | '.join(f"{d['times'].get(k,0):.2f}" for k in times)
        lines.append(f"| {title(r)} | {d['mesh_seconds']:.2f} | {values} | {d['hierarchy']['max_rank']:,} |")



def write(files,store=False):
    groups = {p:read(p) for p in files}
    rows = [r for group in groups.values() for r in group]
    first = rows[0]
    assert all((r['threads'],r['system'],r['cpu'])==(4,'linux',first['cpu']) for r in rows)
    live = [r for r in rows if r['case']=='production']
    lines = ['# Desktop plans and complete sweeps','',
         f"Linux x64 on {first['cpu']}, four-core quota with four native and BLAS workers. "
         'Use a fresh process for each entry, one large solver run at a time. '
         'Short checks, builds and report generation share the host. The early plan '
         'calls overlapped a low-priority Bempp smoke test. The machine has a '
         '16 GiB memory limit. The solver applies a smaller limit based on available memory, '
         'which varies with host load. GB are decimal. MiB are process peak RSS. '
         'The case is the 100 inch assembly rocket at 360 equatorial azimuths '
         'and four complex polarizations. **The true RCS is unknown.**','',
         'PEC denotes bare metal. Loaded uses the 100 + 15j Ω impedance condition. '
         'Layer resolves 2 mm with relative ε = 2.72 − 0.08j and μ = 1.15 − 0.02j. '
         'Bevel applies the [flat cap construction](BEVEL.md). Explicit here uses the '
         'default miter check. Legacy restores the old edge ordering for comparison '
         'with the earlier controls. The other calls use the library as shipped. '
         'Use [the sweep definitions](../checks/large_cases.py) and the options '
         'in the commands below.','',
         '## Plans and estimates','',
         'Plan s and MiB give measured values for calls stopping after the resource estimate. '
         'No RCS exists for a plan. The remaining times and sizes here are predictions '
         'including those made at the start of each actual solve. Peak RAM for a disk '
         'run can equal the available ceiling. Min RAM assumes completed factors can '
         'move to disk. The undiminished disk forecast assumes no 24-bit packing. '
         'A smaller cap can force recompression or a later refusal. A plan can report '
         'estimated RAM above the available limit. That solve would be refused.','',
         '| Run and GHz | Kind | Legacy | Step | Plan s | Plan MiB | Currents | Predicted s | RAM GB | Min RAM GB | Limit GB | Disk GB | Cap GB |',
         '|:---|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    notices = []
    for r in rows:
        step = 'Plan' if r['plan'] else 'Solve'
        if r['case']=='refused':
            notices.append(f"* {title(r)} ({step.lower()}, {r['seconds']:.2f} s, {r['peak_MiB']:.1f} MiB) "
                           f"refused. {r['reason']}")
            continue
        assert r['case']==('plan' if r['plan'] else 'production')
        d = r['plans'][0] if r['plan'] else r['details']
        h = d['hierarchy']
        if d['estimated_bytes']>d['budget_bytes']:
            assert r['plan'] and any('exceeds available budget' in m for m in d['alerts'])
        pred = h.get('forecast_disk',d['estimated_disk_bytes'])
        timing = f"{r['seconds']:.2f} | {r['peak_MiB']:.1f}" if r['plan'] else '– | –'
        flag = 'Yes' if r['legacy'] else 'No'
        lines.append(f"| {title(r)} | {r['kind']} | {flag} | {step} | {timing} | {d['dof']:,} | "
                     f"{d['estimated_seconds']:.1f} | {d['estimated_bytes']/1.e9:.3f} | "
                     f"{h['minimum_with_disk']/1.e9:.3f} | {d['budget_bytes']/1.e9:.3f} | "
                     f"{pred/1.e9:.3f} | {d['estimated_disk_bytes']/1.e9:.3f} |")
        for msg in d['alerts']:
            notices.append(f"* {title(r)} ({step.lower()}) — {msg}")
    if live:
        progress(lines,live)
        cuts(lines,live,store)
        windows = [r for r in live if 'host' in r]
        if windows:
            lines += ['','### Host contention','',
                      'The runner sampled the aggregate Linux /proc/stat counters '
                      'around the solver subprocess. Steal reports the share of '
                      'virtual CPU ticks for which the hypervisor scheduled '
                      'something else. Ticks include all guest CPUs. This is '
                      'context for varying host load. Keep every measured time '
                      'without scaling. CPU / wall uses the solver process only.','',
                      '| run | ticks | steal ticks | steal % | CPU / wall |',
                      '|---|---:|---:|---:|---:|']
            for r in windows:
                ticks = r['host']['ticks']
                fraction = ticks['steal']/sum(ticks.values())
                assert fraction==r['host']['steal_share']
                lines.append(f"| {title(r)} | {sum(ticks.values()):,} | {ticks['steal']:,} | "
                             f"{100.*fraction:.3f} | {r['process_s']/r['seconds']:.3f} |")
    if notices:
        lines += ['','## Alerts and refusals','',*notices]
    lines += ['','## Reproduce from tools/FULL_WAVE','',
              'Use the repository checkout and retain the earlier field CSV files. '
              'Make sure scratch is on a volume with enough free space. To rebuild '
              'from committed records use the last command without `--collect`.','',
              '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4']
    for path,group in groups.items():
        lines += ['(',*[command(r) for r in group],') >'+path]
    lines += ['python -m checks.desktop_report --collect '+' '.join(files),'~~~','']
    (ROOT/'DESKTOP.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    p.add_argument('--collect',action='store_true')
    args = p.parse_args()
    write(args.files,args.collect)
