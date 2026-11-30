"""Try to reconstruct unseen far blocks using columns chosen on other receivers only."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import numpy as np
from scipy.linalg import qr,svd,solve

def examine(manifest,raw):
    records=json.loads(manifest.read_text())
    blocks=defaultdict(list)
    with np.load(raw) as z:
        for row in records['far']:
            i=row['index']
            u=z[f'U{i}'];v=z[f'V{i}']
            r=qr(u,mode='economic',check_finite=False)[1]
            start=0
            for a,b in row['ranges']:
                width=b-a
                weighted=r@v[:,start:start+width]
                if np.linalg.norm(weighted)>0:
                    blocks[(a,b)].append((row['start'],row['stop'],weighted,u,v[:,start:start+width]))
                start+=width
            assert start==v.shape[1]
    rows=[]
    for key,partners in blocks.items():
        partners=sorted(partners,key=lambda t:(t[0],t[1]))
        for nseed in (1,2):
            if len(partners)<=nseed:continue
            seeds=[partners[0]] if nseed==1 else [partners[0],partners[-1]]
            test=partners[1:] if nseed==1 else partners[1:-1]
            samples=np.concatenate([x/np.linalg.norm(x) for _,_,x,_,_ in seeds])
            _,s,basis=svd(samples,full_matrices=False,check_finite=False)
            tail=np.r_[np.sqrt(np.cumsum((s[::-1]**2))[::-1]),0.0]
            rank=max(1,int(np.flatnonzero(tail<=1e-12)[0]))
            b=basis[:rank]
            pivot=qr(b,mode='economic',pivoting=True,check_finite=False)[2][:rank]
            interpolation=solve(b[:,pivot],b,assume_a='gen',check_finite=False)
            for lo,hi,x,uu,vv in test:
                err=float(np.linalg.norm(x[:,pivot]@interpolation-x)/np.linalg.norm(x))
                checks=[]
                held=np.setdiff1d(np.arange(x.shape[1]),pivot)
                for repeat in range(4):
                    rng=np.random.default_rng([20261130,*key,lo,hi,nseed,repeat])
                    rid=rng.choice(hi-lo,min(6,hi-lo),replace=False)
                    cid=rng.choice(held,min(8,len(held)),replace=False)
                    true=uu[rid]@vv[:,cid]
                    fitted=(uu[rid]@vv[:,pivot])@interpolation[:,cid]
                    denominator=np.linalg.norm(true)
                    checks.append(float(np.linalg.norm(fitted-true)/denominator) if denominator else None)
                rows.append(dict(source=key,receiver=[lo,hi],seeds=nseed,width=x.shape[1],selected=rank,error=err,probes=checks))
    result={}
    for num in (1,2):
        sel=[r for r in rows if r['seeds']==num and r['selected']<r['width']]
        if not sel:continue
        errors=np.array([r['error'] for r in sel]);width=sum(r['width'] for r in sel)
        result[str(num)]=dict(count=len(sel),full_width=sum(r['seeds']==num and r['selected']==r['width'] for r in rows),
                             column_fraction=sum(r['selected'] for r in sel)/width,worst=float(max(errors)),
                             median=float(np.median(errors)),passed={str(t):int(np.sum(errors<=t)) for t in (1e-4,1e-8,1e-10)})
    for num in (1,2):
        if str(num) not in result:continue
        cases=[(r['error'],q) for r in rows for q in r['probes'] if r['seeds']==num and r['selected']<r['width']]
        result[str(num)]['probe_trials']={'opportunities':len(cases),'correct_accept':sum(q is not None and e<=1e-8 and q<=5e-10 for e,q in cases),
            'false_accept':sum(q is not None and e>1e-8 and q<=5e-10 for e,q in cases),'refused':sum(q is None or q>5e-10 for _,q in cases),'zero_reference_probes':sum(q is None for _,q in cases)}
    return dict(summary=result,blocks=rows)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('raw',type=Path)
    p.add_argument('--manifests',type=Path,default=Path(__file__).resolve().parent.parent/'shared/results')
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    data={}
    for f in sorted(args.manifests.glob('*-manifest.json')):
        name=f.name.removesuffix('-manifest.json')
        if (args.raw/f'{name}.npz').is_file():data[name]=examine(f,args.raw/f'{name}.npz')
    assert data
    args.out.write_text(json.dumps(data,indent=2)+'\n')
    for name,r in data.items():print(name,r['summary'])
