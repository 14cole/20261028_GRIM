"""Independent 361-angle all-row check at the frequency of the high contrast fixture."""
import os, sys, json
import numpy as np
from unittest.mock import patch
from pathlib import Path
from mono import mono
from score import scores
import model, selective, target
mode=sys.argv[1]
dense=mode=='lu'
checks=[]
native=model.b.sweep.solve
def apply(f,b,*args,**kw):
    rhs=b.copy()
    x=native(f,b,*args,**kw)
    d=Path(os.environ['R'])
    info={'columns':x.shape[1]}
    if dense:
        for label in ('base','interface'):
            with np.load(d/(label+str(len(checks))+'.npz'),allow_pickle=False) as g:
                assert np.array_equal(rhs,g['b'])
                y=g['x']
            pe,eq=f.backward_errors_by_column(y,rhs,rhs-f.a@y)
            info[label]=[pe.tolist(),eq.tolist()]
    else:np.savez(d/(mode+str(len(checks))+'.npz'),x=x,b=rhs)
    checks.append(info)
    return x
selective.mode=mode
if mode=='interface':selective.scale=target.both
with patch.object(model.b.sweep,'solve',apply):
    a,r=mono('grain',736,1.13,np.arange(361.),'dense' if dense else 'weighted','off' if dense else 'auto',1)
assert r['gate'] and len(checks)==4
r.update(checks=checks)
if dense:
    for label in ('base','interface'):
        x=np.load('angles/'+label+'.npy')
        r[label]=scores(x[None],a[None])
        tests=np.concatenate([q[label] for q in checks],axis=1)
        print(label,tests.max(axis=1),int((tests>1e-12).any(axis=0).sum()),r[label]['field'],flush=True)
np.save('angles/'+mode+'.npy',a,allow_pickle=False)
with open('angles/'+mode+'.json','x') as out:json.dump(r,out,allow_nan=False)
