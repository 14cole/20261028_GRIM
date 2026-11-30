"""Recompute channel errors and the independent reference spread from raw fields."""
from pathlib import Path
import json
import numpy as np
import argparse
p=argparse.ArgumentParser()
p.add_argument("folder",nargs="?",type=Path,default=Path(__file__).parent/"results")
a=p.parse_args()
rows=[]
pols=('TE','TM')
def err(test,ref):return float(np.max(abs(test-ref))/np.max(abs(ref)))
schedules={'notch':[(192,3),(128,3),(128,2),(64,3),(64,2),(32,3)],
           'sheet':[(1024,3),(512,3),(1024,2),(256,3),(256,2),(128,3)],
           'circle':[(8,3),(8,2),(4,3)]}
for name,schedule in schedules.items():
    refs={}
    for spec in schedule:
        f=next(a.folder.glob(f'{name}_ref{spec[0]}_p{spec[1]}_*_dense_q0.npz'),None)
        if f:
            with np.load(f) as src:refs[spec]={c:src[c].copy() for c in pols}
    if not refs:continue
    refspec=next(iter(refs));ref=refs[refspec]
    print('reference',name,refspec,{str(k):{p:err(v[p],ref[p]) for p in pols} for k,v in refs.items()})
    for f in sorted(a.folder.glob(name+'_*.json')):
        if not f.with_suffix('.npz').exists():continue
        rec=json.loads(f.read_text())
        if rec['status']!='pass':continue
        with np.load(f.with_suffix('.npz')) as src:
            vals={p:err(src[p],ref[p]) for p in pols}
            other={str(k):{p:err(src[p],v[p]) for p in pols} for k,v in refs.items()}
            series_error={p:err(src[p],src['series_'+p]) for p in pols} if name=='circle' else None
        row=dict(case=name,key=f.stem,panels=rec['panels'],reference=str(refspec),largest= max(vals.values()),errors=vals,
                 other_reference_errors=other,series_error=series_error,wall=rec['outer_s'],rss=rec['peak_mib'])
        q=rec['quality']
        row['conditions']={p:v['values']['condition_est_max'] for p,v in q.get('channels',q.get('channel_gates',{})).items()}
        for chan in q:
            if chan in ('VV','HH'):row['conditions'][chan]=q[chan]['values']['condition_est_max']
        rows.append(row)
        print(f.stem,rec['panels'],*[f'{x:.4g}' for x in vals.values()],row['conditions'])
(a.folder.parent/'score.json').write_text(json.dumps(rows,indent=2)+'\n')
