"""Analyze the complete raw angle arrays and fresh-process receipts. No assembly imports."""
import json
from pathlib import Path
from statistics import median
import numpy as np
p=Path(__file__).resolve().parent
res=p/'results'
def read(n):
    return json.loads((res/(n+'.json')).read_text())
def field(n):
    with np.load(res/(n+'.npz')) as f:
        a=np.vstack([f[k] for k in ('TE','TM')])
        assert np.array_equal(f['angles'],np.arange(0.,360.,2.)) and a.shape==(2,180) and np.isfinite(a).all()
    return a
def delta(a,b):
    return (np.max(np.abs(a-b),axis=1)/np.max(np.abs(b),axis=1)).tolist()
fields={};runs={}
for path in sorted(res.glob('*.host.json')):
    tag=path.name.removesuffix('.host.json');r=read(tag);host=read(tag+'.host')
    ops=r['operators'];stats=[x for op in ops for x in op['stats']]
    sample=max((max(float(t.get('sample_error') or 0),float(t.get('scaled_sample_error') or 0)) for t in stats),default=None)
    checks=[x for op in ops for x in op['exhaustive']]
    rows=[d for x in checks for d in x['lists']]
    rec=dict(published=r['published'],kind=r['mode'],list_tol=r['list_tol'],gate=r['operator_gate'],density=r['density'],instrumented=r['audit'],wall_s=host['wall_s'],peak_MiB=r['peak_MiB'],H_build_s=sum(op['assembly_s'] for op in ops),builds=len(ops),build_shape=[(op['n'],op['targets'],op['tolerance']) for op in ops],fetched=sum(op['stats'][0]['entries'] for op in ops),sample=sample,
       h_rejections=[op['rejection'] for op in ops if 'rejection'in op],first_assembly={k:ops[0]['stats'][0].get(k) for k in ('rank','far','entries','near_exact_entries','sample_exact_entries')} if ops else {})
    if rows:
       rec['exhaustive']=dict(lists=len(rows),entries=sum(x['entries'] for x in checks),
        failed_release=sum(d['max']>1e-11 or d['scaled']>1e-11 for d in rows),failed_gate=sum(d['max']>r['operator_gate'] or d['scaled']>r['operator_gate'] for d in rows),
        max_single=max(max(d['max'],d['scaled']) for d in rows),max_complete=max(max(c['max_total_row'],c['max_scaled_row']) for c in checks),
        max_scaled_F_over_requested_list_target=max(d['scaled_Frobenius_over_list_target'] for d in rows))
    if r['published']:
        fields[tag]=field(tag)
        rec.update(backend=r['metadata']['linear_backend'],panels=r['metadata']['panel_count'],residual=r['metadata']['residual_norm_max'],certified=r['metadata']['mesh_convergence_certified'])
    else:rec['reason']=r['error'].split(' Dense override')[0]
    runs[tag]=rec
for tag in ('volume-10','volume-15'):
    if (res/(tag+'.npz')).exists():fields[tag]=field(tag)
for n,r in runs.items():
    if n not in fields:continue
    r['discrepancies']={k:delta(fields[n],fields[k]) for k in ('p1-stock','p1-dense','ref18','ref24','ref-grade7','volume-15','auto-stock') if k in fields}
priced={}
for tag,k in runs.items():
    if '-r' in tag or k['instrumented']:continue
    group=[v for t,v in runs.items() if t==tag or t.startswith(tag+'-r')]
    times=[v['wall_s'] for v in group]
    priced[tag]=dict(times=times,range=[min(times),max(times)],median=median(times),median_peak=median(v['peak_MiB'] for v in group),outcomes=[v['published'] for v in group])
    if len(group)>1:
       assert len(set(v['published'] for v in group))==1
       for t in runs:
          if t.startswith(tag+'-r') and t in fields: assert np.array_equal(fields[t],fields[tag]),t
refs={}
for a,b in [('ref18','ref24'),('ref24','volume-15'),('ref-grade4','ref-grade7'),('ref-grade7','volume-15'),('volume-10','volume-15'),('p1-dense','p1-stock')]:
    if a in fields and b in fields:refs[a+'_vs_'+b]=delta(fields[a],fields[b])
obj=dict(reference_spreads=refs,prices=priced,records=runs)
(p/'summary.json').write_text(json.dumps(obj,indent=2)+'\n')
for n,row in priced.items():
    r=runs[n]
    print(n,'%.2f'%row['median'],round(row['median_peak']),r.get('backend'),r.get('discrepancies',{}).get('p1-dense'),r.get('discrepancies',{}).get('volume-15'))
for n,row in runs.items():
    if row.get('exhaustive'):print(n,'audit',row['exhaustive'])
print('reference spreads:',refs)
