from pathlib import Path
import json
import numpy as np
home=Path(__file__).resolve().parent
def compare(test,ref):
    return {p:float(np.max(abs(test[p]-ref[p]))/np.max(abs(ref[p]))) for p in ('TE','TM')}
def namefields(z,tag=''):
    return {p:z[tag+p] for p in ('TE','TM')}
def build():
 result={}
 for path in sorted((home/'results').glob('*/record.json')):
    rec=json.loads(path.read_text());name=rec['name'];f=rec['ghz'];case=rec['case']
    refs={}
    for fref in sorted((home/'references').glob(f'{case}-{f:g}-*.npz')):
       with np.load(fref) as xr:refs[fref.stem.rsplit('-',2)[-2]+'-'+fref.stem.rsplit('-',2)[-1]]=namefields(xr)
    refname=f's{112 if f==15 else 80}-P3'
    if refname not in refs:refname='s48-P3' if 's48-P3' in refs else None
    ref=refs.get(refname)
    row=dict(case=case,freq=f,accepted=rec['accepted'],time=rec['seconds'],rss_mib=rec['peak_mib'],history=[],ref_primary=refname)
    row['reference_spread']={label:compare(x,ref) for label,x in refs.items()}
    with np.load(path.parent/'fields.npz') as z:
      for step in rec['steps']:
        i=step['index'];pre=namefields(z,f'{i}_base_');post=namefields(z,f'{i}_fine_')
        delta=compare(pre,post);assert max(abs(delta[x]-step['change'][x]) for x in delta)<1e-14
        err={label:compare(post,x) for label,x in refs.items()}
        ratio=step['panels'][1]/step['panels'][0]
        est={p:x/(ratio-1) for p,x in delta.items()} if ratio>1+1e-9 else {}
        row['history'].append(dict(p=step['p'],panels=step['panels'],accepted=step['accepted'],change=delta,field_errors=err,richardson=est,condition=step['condition']))
      if rec['accepted']:
        meta=rec['meta'];row.update(method=meta.get('adaptive_mesh'),mesh_strategy=meta.get('mesh_strategy_used'),errors={label:compare(namefields(z),x) for label,x in refs.items()})
        row['reported_drift']=meta['mesh_convergence'].get('complex_max_normalized')
        row['reported_estimate']=meta['mesh_convergence'].get('estimated_published_complex_max_normalized')
      else:row['error']=rec['message']
    result[name]=row
 return result
if __name__=='__main__':
 print(json.dumps(build(),indent=2,allow_nan=False))
