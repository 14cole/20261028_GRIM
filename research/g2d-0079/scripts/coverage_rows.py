"""coverage_rows.py SPEC: added after the freeze. Which far blocks would each choice of exact check rows see?

A whole-block fault is seen exactly when a checked row couples to that block (24 of 24 trials in fault.py).
Compares the study's 48 random rows with rows spread evenly: k random rows per leaf box."""
import sys,json,time
path=sys.argv[1];sys.argv=['x',path,'x']
import dissect,solve,numpy as np
from fmm import Tree
spec=json.load(open(path))
with solve.execution_scope(dict(solve.options('fmm',1,9.,1),rhs_compression='off'),limit_blas=True):
    scene=solve.build(spec);g=spec['ghz'];f=dissect.capture(scene,g,'TE',spec.get('degree',1));o=f['oracle'];n=o.n
    pts=len(np.unique(np.round(f['xy'],12),axis=0));t=Tree(f['xy'],f['radius'],int(round(150*max(1.,n/pts))),.8)
    parents={c for c in range(len(t.start)) if any(t.start[c]<=t.start[d] and t.stop[d]<=t.stop[c] and (t.start[c],t.stop[c])!=(t.start[d],t.stop[d]) for d in range(len(t.start)))}
    leaves=[c for c in range(len(t.start)) if c not in parents];pairs=[(a,c) for a in t.far for c in t.far[a]]
    def seen(sample):
        s=time.perf_counter();E=np.concatenate([o.get(sample,np.arange(q,min(n,q+2048))) for q in range(0,n,2048)],axis=1)!=0;cost=time.perf_counter()-s
        E=E[:,t.order];pos=np.empty(n,int);pos[t.order]=np.arange(n);p=pos[sample]
        return sum(bool(E[(p>=t.start[a])&(p<t.stop[a]),t.start[c]:t.stop[c]].any()) for a,c in pairs),cost
    out=dict(name=spec['name'],n=n,leaves=len(leaves),far_blocks=len(pairs),rows={})
    for label,pick in [('48 random',lambda r:np.sort(r.choice(n,min(48,n),replace=False)))]+[(f'{k} per leaf',lambda r,k=k:np.sort(np.concatenate([r.choice(t.order[t.start[c]:t.stop[c]],k,replace=False) for c in leaves]))) for k in(1,2,4)]:
        v=[];sz=0;cost=[]
        for seed in(7,1,2):
            s=pick(np.random.default_rng(seed));a,b=seen(s);v.append(len(pairs)-a);cost.append(b);sz=len(s)
        out['rows'][label]=dict(rows=sz,blocks_missed=v,seconds=round(min(cost),2))
print(json.dumps(out))
