"""Offline same-angle complex-field, cost, repeat, and reference agreement checks."""
import json
from pathlib import Path
import re
import numpy as np
p=Path(__file__).resolve().parent
modes=('TE','TM')
def diff(x,y):
    return float(np.max(np.abs(x-y))/max(np.max(np.abs(y)),np.finfo(float).tiny))
def field_errors(a,b):
    return {k:diff(a[k],b[k]) for k in modes}
def median(vals):
    return float(np.median(vals))
def reference_list(scene,count):
    base=p.parent/'reference' if count==180 else p/'full_angle_reference'
    out=[]
    for path in base.glob(scene+'_s*.npz'):
        m=re.fullmatch(scene+r'_s(\d+)(?:_p(\d+))?',path.stem)
        if m:
            sub,deg=int(m[1]),int(m[2] or 1)
            out.append((deg,sub,path.stem,np.load(path)))
    return sorted(out,key=lambda t:t[:2])
def mode_keep(x,target):
    n=len(x)
    h=np.fft.fft(x)
    ms=np.abs(np.fft.fftfreq(n)*n)
    for order in range(1,n//2+1):
        test=np.fft.ifft(np.where(ms<=order+1.e-8,h,0))
        if diff(test,x)<target:return order
    return n//2
snapshots={}
for case in ('regular32','asymmetric','near_gap'):
    for count in (180,360):
        refs=reference_list(case,count)
        if not refs:continue
        paths=[item for i,item in enumerate(refs) if i==len(refs)-1 or refs[i+1][0]!=item[0]]
        snapshots[(case,count)]=paths
background={}
for tag,l in snapshots.items():
    rr=reference_list(*tag)
    row={}
    for deg,sub,name,x in l:
        previous=[t for t in rr if t[0]==deg and t[1]<sub]
        if previous:
            s=previous[-1]
            row[name+'_previous_'+s[2]]=field_errors(x,s[3])
    if len(l)>1:
        row[l[-2][2]+'_versus_'+l[-1][2]]=field_errors(l[-2][3],l[-1][3])
    background[str(tag)]=row
records={}
for rec in sorted((p/'results').glob('*/record.json')):
    d=json.loads(rec.read_text());scene,n=d['fixture'],d['angle_count']
    data=np.load(rec.parent/'fields.npz')
    angles=data['angles_deg']
    refs=snapshots.get((scene,n),[])
    outfile=dict(accepted=d['accepted'],status=d['status'],target=d['target'],scene=scene,angles=n,
                 elapsed=d['wall'],cpu=d['cpu'],peak_mib=d['peak_MiB'],levels=len(d['levels']),per_level=[])
    for idx,level in enumerate(d['levels']):
        fields={k:data[f'{idx}_{k}'] for k in modes}
        assert all(np.array_equal(angles,rr['angles_deg']) for _,_,_,rr in refs)
        errs={name:field_errors(fields,rr) for _,_,name,rr in refs}
        outfile['per_level'].append(dict(unknowns=level['unknowns'],changes=level['change'],oracle_errors=errs))
    outfile['last']=outfile['per_level'][-1]
    outfile['largest_linear_relative_residual']=max(ll['diagnostic'][pol]['max_relative_residual'] for ll in d['levels'] for pol in modes)
    outfile['peak_estimated_condition']=max(ll['diagnostic'][pol]['condition_estimate'] for ll in d['levels'] for pol in modes)
    if n==360:
        half_id=scene+'_'+('1e-3' if d['target']==1e-3 else '1e-4')+'_r1'
        counterpart=np.load(p/'results'/half_id/'fields.npz')
        other=json.loads((p/'results'/half_id/'record.json').read_text())
        oc=len(other['levels'])-1
        outfile['shared_grid_complex_error']={k:diff(fields[k][::2],counterpart[f'{oc}_{k}']) for k in modes}
        outfile['farfield_angular_order_after_solve']={k:mode_keep(v,d['target']) for k,v in fields.items()}
    records[rec.parent.name]=outfile
shipping={}
for scene,count in snapshots:
    c={}
    for route in ('automatic','dense','compressed'):
        paths=sorted((p.parent/'shipping'/'results').glob(f'{scene}_{route}_{count}_r*.json'))
        if not paths:continue
        rows=[]
        for path in paths:
            d=json.loads(path.read_text())
            if not d['success'] or d.get('trace'):continue
            f=np.load(path.with_suffix('.npz'))
            errs={name:field_errors(f,ref) for _,_,name,ref in snapshots[(scene,count)]}
            rows.append(dict(wall=d['wall_s'],peak_mib=d['peak_rss_mib'],to_reference=errs,filename=path.stem))
        if rows:c[route]=dict(runs=rows,wall=median([r['wall'] for r in rows]),
                               peak_mib=median([r['peak_mib'] for r in rows]))
    shipping[str((scene,count))]=c
res=dict(reference_agreement=background,runs=records,shipping=shipping)
(p/'summary.json').write_text(json.dumps(res,indent=2)+'\n')
for name,r in records.items():
 print(name,r['status'],r['levels'],r['last']['unknowns'],round(r['elapsed'],2),round(r['peak_mib']),r['last']['oracle_errors'])
for case,r in shipping.items(): print(case,[(k,len(v['runs']),round(v['wall'],2),v['runs'][0]['to_reference']) for k,v in r.items()])
print('reference agreement',background)
