"""Score fields, placed/actual meshes, ray visibility and clock evidence from the retained jobs."""
from pathlib import Path
import json
import numpy as np
root=Path(__file__).resolve().parent
res=root/'results'
def read(p):
    with np.load(p) as a:
        if 'angles' in a:np.testing.assert_array_equal(a['angles'],np.arange(0,360,2))
        out={k:a[k] for k in ('TE','TM')}
    assert all(x.shape==(180,) and np.iscomplexobj(x) and np.all(np.isfinite(x)) for x in out.values())
    return out
def compare(x,y):
    return {p:float(max(abs(x[p]-y[p]))/max(abs(y[p]))) for p in x}
summary={}
for case in ['blocked','open']:
    fine=next((p for lev in ('36-13','28-13','18-11') if (p:=res/f'{case}-fem-{lev}.npz').exists()))
    ref=read(fine)
    rows={}
    for path in sorted(res.glob(case+'-*.json')):
        tag=path.stem.removeprefix(case+'-');job=json.loads(path.read_text())
        if tag.startswith('native-'):
            row=dict(ok=job['ok'],reason=job.get('reason'),panels=job.get('panels'),quality=job.get('accepted'),wall=job['wall_s'],cpu_s=job['cpu_s'],process_peak_MiB=job['MiB'])
            with np.load(path.with_suffix('.npz')) as data:
                np.testing.assert_array_equal(data['angles'],np.arange(180)*2.)
                for name in ('coarse','fine','published'):
                    if name+'_TE' in data:row[name+'_errors']=compare({p:data[name+'_'+p] for p in ref},ref)
                if 'fine_TE' in data and 'coarse_TE' in data:
                    row['pair_change']=compare({p:data['coarse_'+p] for p in ref},{p:data['fine_'+p] for p in ref})
                if 'published_TE' in data and tag=='native-20':
                    ext=read(res/f'{case}-strict-none-2-6.npz')
                    row['vs_claude_route']=compare({p:data['published_'+p] for p in ref},ext)
            rows[tag]=row
            continue
        if 'mesh' in tag and 'fem' not in tag or 'guard' in tag:continue
        row={k:job.get(k) for k in ('ok','wall','cpu_s','process_peak_MiB','panels_planned','reason') if k in job}
        meta=job.get('info',{})
        for k in ('panels','unknowns','condition_1','residual','quality_passed'):
            if k in meta:row[k]=meta[k]
        if tag.startswith('fem-'):
            row.update(seconds=job['wall_s'],MiB=job['peak_MiB'],unknowns=job['unknowns'])
        arr=path.with_suffix('.npz')
        if arr.exists():
            row['vs_volume_reference']=compare(read(arr),ref)
            for fmt in ('ghost-exact-3-5','multi-exact-6-6','ghost-exact-8-11'):
                if (rp:=res/f'{case}-{fmt}.npz').exists():row['vs_'+fmt]=compare(read(arr),read(rp))
        rows[tag]=row
    rays={}
    for path in sorted(res.glob(case+'-mesh-*.json')):
        d=json.loads(path.read_text());rays[d['name']]=dict(panels=d['panels_planned'],projections=d['placement']['projections'],
            bisections=d['placement']['facing_bisections'],rays_through_edges=sum(bool(r['hits']) for r in d['trace']),example=d['target'])
    guard={}
    control=res/f'{case}-guard-exact-6-6.json'
    if control.exists():
        measured=json.loads(control.read_text())
        guard=dict(sigma=measured['sigma'],cutoff=0.01,refusal=measured['sigma']<0.01)
    first=res/f'{case}-multi-exact-6-6.npz'
    second=res/f'{case}-multi-exact-8-10.npz'
    if first.exists() and second.exists():
        change=compare(read(first),read(second))
        guard.update(pair_change=change,unguarded_pair_at_1e_3=max(change.values())<=.0005,unguarded_pair_at_1e_4=max(change.values())<=.00005)
    summary[case]=dict(reference=fine.stem,rows=rows,rays=rays,guard=guard)
(root/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
for k,v in summary.items():
    print(k,'vs',v['reference'])
    for tag,row in v['rows'].items():
        e=row.get('vs_volume_reference',{})
        print(tag,*(f'{x:.3g}' for x in e.values()),round(row.get('wall',row.get('seconds',0)),2),row.get('panels',row.get('unknowns','')),(row.get('reason') or '')[:48])
