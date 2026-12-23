"""summary.py WORK [OUT.json]: every run against dense and, where one exists, against the exact series."""
import json,sys,numpy as np
from pathlib import Path
from reference import exact
W=Path(sys.argv[1]);C=Path(__file__).parents[1]/'cases';rows=[];cache={}
load=lambda p:json.load(open(p))
def rel(a,b):return (abs(a-b).max(0)/abs(b).max(0)).tolist()
for p in sorted(C.glob('*.json')):
    s=load(p);n=s['name'];f=W/'fields'
    if not (f/(n+'-dense.json')).exists():continue
    def field(arm):
        for tag in('','-gate_off'):
            q=f/f'{n}-{arm}{tag}.npy'
            if q.exists() and (load(q.with_suffix('.json'))['status']!='refused'):return np.load(q)
    d=field('dense');row=dict(name=n,group=s['group'],ghz=s.get('ghz'));e=None
    if 'bodies' in s and s.get('series',True) and s['group'] in('series','low','large','null') and 'pec_' not in n:
        a=np.linspace(*s['scan'][:2],s['scan'][2]) if 'scan' in s else np.arange(361.);x=s.get('extra',30)
        # at very low frequency high orders underflow, so fall back to the most orders that stay finite
        for lo,hi in((x,x+14),(16,20),(9,12),(6,8)):
            with np.errstate(all='ignore'):e=exact(s,a,hi);row.update(series_uncertainty=max(rel(exact(s,a,lo),e)),series_orders=hi)
            if np.isfinite(e).all() and row['series_uncertainty']<1e-7:break
            e=None
    for arm in('dense','fmm','compressed'):
        j=f/f'{n}-{arm}.json'
        if not j.exists():continue
        m=load(j);y=field(arm);r=dict(status=m['status'],condition=m.get('condition'),residual=m.get('residual'),n=m.get('n'),seconds=m['seconds'],peak_MiB=m['peak_MiB'],sha=m.get('sha'))
        o=f/f'{n}-{arm}-gate_off.json'
        if m['status']!='accepted':
            r['error']=m.get('error')
            if o.exists():
                k=load(o);r.update(gate_off=k['status'],condition=k.get('condition'),residual=k.get('residual'),n=k.get('n'),gate_off_error=k.get('error'))
        if y is not None and d is not None and arm!='dense':r['vs_dense']=rel(y,d)
        if y is not None and e is not None:r['vs_series']=rel(y,e)
        z=W/'split'/(n+'.npz')
        if y is not None and z.exists():
            q=np.load(z);r['vs_refined']=rel(y,np.column_stack([q['VV_reference'],q['HH_reference']]))
        row[arm]=r
    j=W/'split'/(n+'.json')
    if j.exists():row['split']=load(j)['channels']
    rows.append(row)
if len(sys.argv)>2:json.dump(rows,open(sys.argv[2],'w'),separators=(',',':'))
g=lambda v:'   -   ' if v is None else '%.1e'%(max(v) if isinstance(v,list) else v)
print('%-18s %5s %7s | %-8s %7s %7s | %-8s %7s | dense/series fmm/series | operator, total by setting'%('case','n','cond','fmm','error','resid','compr','error'))
for r in rows:
    d,F,c=(r.get(k,{}) for k in('dense','fmm','compressed'))
    sp='; '.join('%s %s/%s'%('%g:%d'%(q['fmm_tolerance'],q['leaf']),g(max((r['split'][ch]['runs'][i].get('operator_field',np.nan) for ch in r['split']),default=None)),g(max(r['split'][ch]['runs'][i].get('total_field',np.nan) for ch in r['split']))) for i,q in enumerate(r['split']['VV']['runs'])) if 'split' in r else ''
    ref=g(max(v['reference_first_pass'] for v in r['split'].values())) if 'split' in r else ''
    print('%-18s %5s %7s | %-8s %7s %7s | %-8s %7s | %s %s | %s ref %s | refined: dense %s fmm %s'%(r['name'],d.get('n'),g(d.get('condition')),(d.get('status','')[:3]+'>'+F.get('status','')[:3]),g(F.get('vs_dense')),g(F.get('residual')),c.get('status','')[:8],g(c.get('vs_dense')),g(d.get('vs_series')),g(F.get('vs_series')),sp,ref,g(d.get('vs_refined')),g(F.get('vs_refined'))))
