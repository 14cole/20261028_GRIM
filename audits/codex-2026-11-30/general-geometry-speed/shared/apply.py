"""Compare shipping far matmat and shared-source matmat, using the same shipping row packing."""
import argparse,json,sys,time
from pathlib import Path
from statistics import median
import numpy as np
from scipy.linalg import qr,svd

root=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('stem');p.add_argument('--nrhs',type=int,default=180)
a=p.parse_args();stem=a.stem
meta=json.loads((root/'results'/(stem+'-manifest.json')).read_text())
ranks=json.loads((root/'results'/(stem+'-ranks.json')).read_text())
with np.load(a.raw/(stem+'.npz')) as z: arr={key:z[key] for key in z.files}
n=meta['n']
rng=np.random.default_rng(20261130)
x=np.ascontiguousarray(rng.normal(size=(n,a.nrhs))+1j*rng.normal(size=(n,a.nrhs)))
rows=[];groups={}
for row in meta['far']:
    i=row['index'];u,v=arr[f'U{i}'],arr[f'V{i}']
    off=0;parts=[];coord=[]
    for lo,hi in row['ranges']:
        sub=v[:,off:off+hi-lo]; off+=hi-lo
        span=(lo,hi)
        coord.append(np.arange(lo,hi))
        parts.append((span,sub))
        groups.setdefault(span,[]).append((i,sub))
    rows.append((row['start'],row['stop'],u,v,np.concatenate(coord),parts))
plan={tuple(rec['source_span']):next(t for t in rec['tests'] if t['tolerance']==1e-12) for rec in ranks['source_groups']}
start=time.perf_counter()
rleft={i: qr(u,mode='economic',check_finite=False)[1] for i,(_,_,u,*_) in enumerate(rows)}
bases={};cs={}
for span,items in groups.items():
    entry=plan[span]
    normalized=[]
    for i,sub in items:
        weighted=rleft[i]@sub
        normalized.append(weighted/max(np.linalg.norm(weighted),1e-300))
    material=np.vstack(normalized)
    _,_,full=svd(material,full_matrices=False,check_finite=False)
    # Include rank selection, recomputed here, plus physical residual verification.
    tails=[]
    for part in normalized:
        z=part@full.conj().T
        tails.append(np.r_[np.cumsum(np.sum(abs(z)**2,axis=0)[::-1])[::-1],0.])
    chosen=int(np.flatnonzero(np.sqrt(np.max(tails,axis=0))<.95e-12)[0])
    s=chosen
    width=span[1]-span[0]; ranksum=sum(v.shape[0] for i,v in items)
    good=(width+ranksum)*s<width*ranksum
    assert good==entry['shared_chosen'] and s==entry['joint_rank']
    if not good:continue
    b=np.ascontiguousarray(full[:s]);bases[span]=b
    for i,sub in items:
        cc=np.ascontiguousarray(sub@b.conj().T)
        cs[(i,span)]=cc
        u=rows[i][2];exact=u@sub;recon=u@(cc@b)
        assert np.linalg.norm(exact-recon) <= (1e-12+1e-15)*np.linalg.norm(exact)
packed=[]
for i,(_,_,u,v,ids,parts) in enumerate(rows):
    packed.append(np.ascontiguousarray(np.hstack([cs.get((i,span),sub) for span,sub in parts])))
conversion_s=time.perf_counter()-start

def baseline():
    y=np.zeros((n,x.shape[1]),complex)
    for lo,hi,u,v,ids,parts in rows:
        y[lo:hi] += u@(v@x[ids])
    return y

def per_block():
    y=np.zeros((n,x.shape[1]),complex)
    for lo,hi,u,v,ids,parts in rows:
        vprod=sum(sub@x[l:h] for (l,h),sub in parts)
        y[lo:hi]+=u@vprod
    return y

def shared():
    y=np.zeros((n,x.shape[1]),complex)
    project={span:b@x[span[0]:span[1]] for span,b in bases.items()}
    for i,(lo,hi,u,v,ids,parts) in enumerate(rows):
        rhs=np.concatenate([project.get(span,x[span[0]:span[1]]) for span,_ in parts])
        y[lo:hi]+=u@(packed[i]@rhs)
    return y
methods={'original_packed':baseline,'original_piecewise':per_block,'shared_packed':shared}
truth=baseline()
measure={}
for method,fn in methods.items():
    y=fn();measure[method]={'kernel_s':[],'cpu_s':[],'rel_frob':float(np.linalg.norm(y-truth)/np.linalg.norm(truth)),
           'rel_peak':float(np.max(abs(y-truth))/np.max(abs(truth)))}
order=['original_packed','shared_packed','original_piecewise']
for rep in range(7):
    order=order[1:]+order[:1]
    seq=order if rep%2==0 else order[::-1]
    for method in seq:
        start=time.perf_counter();cpu=time.process_time()
        for _ in range(3):y=methods[method]()
        measure[method]['kernel_s'].append((time.perf_counter()-start)/3)
        measure[method]['cpu_s'].append((time.process_time()-cpu)/3)
for r in measure.values():r['median_wall_s']=median(r['kernel_s']);r['median_cpu_s']=median(r['cpu_s'])
z=dict(operator=stem,n=n,rhs=a.nrhs,seed=20261130,conversion_seconds=conversion_s,
       conversion_excludes='loading standard factors, optional multi-tolerance report, peak-memory monitoring',
       applications=measure,group_count=len(groups),converted=len(bases))
(root/'results'/(f'{stem}-apply-{a.nrhs}.json')).write_text(json.dumps(z,indent=2)+'\n')
print(stem,a.nrhs,conversion_s,{k:(v['median_wall_s'],v['rel_frob']) for k,v in measure.items()},flush=True)
