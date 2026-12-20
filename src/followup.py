"""Fixed-mesh controls on high contrast near a discrete null and on two material controls."""
import json,sys,os
import numpy as np
from pathlib import Path
from unittest.mock import patch
import model,locate
from audit import grid
from score import scores,load
from scenes import spec

def angles(n,case):
    if n==spec[case][0]:
        return grid(case)
    pts=Path('extra')/(str(n)+'-points.json')
    orig=spec[case]
    spec[case]=(n,*orig[1:])
    if not pts.exists():
        rec=locate.get(case)
        assert len(rec['roots'])==2
        with pts.open('x') as f:json.dump(rec,f,indent=1)
    return grid(str(n),folder='extra')

def work(case,n,trial):
    inc,obs=angles(n,case)
    tag=case+'-'+str(n)
    root=Path('extra')
    tmp=Path(os.environ['R'])
    mode='dense' if trial=='lu' else 'weighted'
    tol=dict(lu=1.,w=1.,h=.5,q=.25,t=.1)[trial]*1e-12
    b=model.b; idx=0; checks=[]
    orig=b.sweep.solve
    def solve(fac,rhs,*args,**kwargs):
        nonlocal idx
        key=tag+'-'+str(idx)
        v=rhs.copy()
        x=orig(fac,rhs,*args,**kwargs)
        if mode!='dense':
            np.savez(tmp/(key+'-'+trial+'.npz'),b=v,x=x,ret=v-fac.a.matmul(x))
        else:
            for k in ('w','h','q','t'):
                with np.load(tmp/(key+'-'+k+'.npz')) as ar:
                    assert np.array_equal(v,ar['b'])
                    y=ar['x'];ret=ar['ret']
                res=v-fac.a@y
                stats=dict(trial=k,pol=idx)
                for name,z in [('total',res),('operator',res-ret),('retained',ret)]:
                    ph,eq=fac.backward_errors_by_column(y,v,z)
                    stats[name]=[ph.tolist(),eq.tolist()]
                checks.append(stats)
        idx+=1
        return x
    with patch.object(b.sweep,'solve',solve),patch.object(model.hm,'TOLERANCE',tol):
        f,rec=model.run(case,mode,inc,obs,n=n)
    assert idx==2
    if mode!='dense':
        assert all(q['tolerance']==tol for q in rec['ops'])
    rec.update(trial=trial,checks=checks)
    assert rec['gate']
    key=root/(tag+'-'+trial)
    with key.with_suffix('.json').open('x') as out:json.dump(rec,out,indent=1)
    np.savez_compressed(key.with_suffix('.npz'),inc=inc,obs=obs,fields=f)
    print(key,rec['unknowns'],rec['cond'],round(rec['seconds'],1),flush=True)
if __name__=='__main__':work(sys.argv[1],int(sys.argv[2]),sys.argv[3])
