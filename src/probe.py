"""Record compressed fits. A subsequent fresh dense process audits every returned column."""
import os,sys
from pathlib import Path
import json,numpy as np
from unittest.mock import patch
import model,selective
from scenes import spec
from audit import grid
from score import scores
def inputs(n):
    name='grain'
    if n==736:return grid(name,folder=os.environ['NULLS']+'/raw')
    return grid(str(n),folder=os.environ['NULLS']+'/extra')
def work(n,mode,case='grain',root='raw',threads=1):
    inc,obs=inputs(n)
    return experiment(n,case,inc,obs,mode,root,threads)
def experiment(n,case,inc,obs,mode,folder='raw',threads=1,stem='',rhs='off'):
    dense=mode.startswith('lu')
    tag=case+str(n)+stem
    out=Path(folder)
    key=out/(tag+'-'+mode)
    assert not key.with_suffix('.json').exists()
    selective.mode='base' if dense else mode
    selective.events.clear()
    stats=[];idx=0
    orig=model.b.sweep.solve
    def hook(f,b,*args,**kw):
        nonlocal idx
        v=b.copy()
        x=orig(f,b,*args,**kw)
        base=Path(os.environ['R'])/(tag+'-'+str(idx)+'-')
        if dense:
            for g in sorted(base.parent.glob(base.name+'*.npz')):
                with np.load(g,allow_pickle=False) as rec:
                    assert np.array_equal(v,rec['b'])
                    y=rec['x']; ret=rec['r']
                diff=v-f.a@y
                check=dict(mode=g.stem[len(base.name):],index=idx)
                for item,z in [('total',diff),('retained',ret),('operator',diff-ret)]:
                    ph,eq=f.backward_errors_by_column(y,v,z)
                    check[item]=[ph.tolist(),eq.tolist()]
                stats.append(check)
        else:
            with open(str(base)+mode+'.npz','wb') as fp:np.savez(fp,b=v,x=x,r=v-f.a.matmul(x))
        idx+=1
        return x
    with patch.object(model.b.sweep,'solve',hook):
        a,r=model.run(case,'dense' if dense else 'weighted',inc,obs,n=n,threads=threads,rhs='off' if dense else rhs)
    assert idx==2 and np.isfinite(a).all()
    r.update(events=selective.events,mode=mode,checks=stats)
    np.savez_compressed(key.with_suffix('.npz'),inc=inc,obs=obs,fields=a)
    with key.with_suffix('.json').open('x') as fp:json.dump(r,fp,allow_nan=False)
    print(tag,mode,r['backend'],r['gate'],round(r['seconds'],1),r.get('requests'),len(selective.events),flush=True)
    if case=='grain' and not stem:
        ref=Path(os.environ['NULLS'])/'extra'/('grain-'+str(n)+'-lu.npz')
        d=np.load(ref)['fields'];s=scores(a,d)
        print(mode,s['field'],s['floor'],s['floor_miss'],flush=True)
if __name__=='__main__':work(int(sys.argv[1]),sys.argv[2])
