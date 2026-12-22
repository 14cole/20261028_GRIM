"""Explain the new boundary miss on the two-body holdout. No timing selection."""
from job import D,trial,install
import sys
sys.path.insert(0,str(D))
from scale import new
import os,json,sys,numpy as np
from pathlib import Path
key='pebbles'
out=D/'work'/key
target=D/'isolate'
cases=dict(radial=('radial','standard','auto','compressed'),stream=('stream','standard','auto','compressed'),
  baseRhs=('stock','standard','off','compressed'),jointRhs=('joint','standard','off','compressed'),
  weighted=('stock','weighted','auto','compressed'),weightedJoint=('joint','weighted','auto','compressed'),
  denseJoint=('joint','standard','off','dense'),ref=('stock','standard','off','dense'))
def run(tag):
    arm,fit,rhs,method=cases[tag]
    target.mkdir(exist_ok=True)
    trial.specimen=new
    install(arm)
    default=trial.execution_scope
    def setup(o,**kw):
        o.update(rhs_compression=rhs,factorization=method)
        if method=='dense':o.update(dense_residual_storage='memory')
        return default(o,**kw)
    trial.execution_scope=setup
    trial.entry(key,'dense' if tag=='ref' else 'weighted' if fit=='weighted' else 'stock',0,target,tag,1)
def load(d,k):
    f=json.loads((d/(k+'.json')).read_bytes())
    v=np.load(d/(k+'.npy'),allow_pickle=False)
    assert trial.sha(v)==f['fields']
    return f,v
def combine():
    ref,base=load(out,'ref')
    check,y=load(target,'ref')
    assert np.array_equal(y,base) and check['mesh']==ref['mesh']
    _,orig=load(out,'compressedstock')
    _,joint=load(out,'compressedjoint')
    _,newdense=load(target,'denseJoint')
    scores=[]
    for a in ('compressedstock','compressedjoint',*list(cases)[:-1]):
        d,doc=(out,ref) if a.startswith('compressed') else (target,check)
        r,f=load(d,a)
        assert r['scene']==ref['scene'] and r['mesh']==ref['mesh'] and r['quality']
        assert [b['b'] for b in r['batches']]==[b['b'] for b in ref['batches']]
        vv=trial.compare(f,base)
        assert vv==doc['comparisons'][a]
        err=abs(f-base)/abs(base).max(axis=0)
        audits=[b['audit'][a] for b in doc['batches']]
        z=dict(arm=a,condition=r['condition'],n=r['n'],backend=r['backend'],factor_rhs=r['rhs'],physics=max(t[0] for t in audits),
           equilibrated=max(t[1] for t in audits),p_miss=sum(t[2] for t in audits),eq_miss=sum(t[3] for t in audits),
           delta_stock=trial.compare(f,orig)['peak'],delta_joint=trial.compare(f,joint)['peak'],
           vs_new_dense=trial.compare(f,newdense)['peak'],hh_241_244=err[241:245,1].tolist(),
           missed=np.argwhere(err>1.e-10).tolist(),fields=r['fields'],**vv)
        scores.append(z)
        print(a,vv['peak'],vv['misses'],z['delta_stock'],z['vs_new_dense'],z['equilibrated'],flush=True)
    (D/'results/pebbles.json').write_text(json.dumps(scores,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='report':combine()
    else:run(sys.argv[1])
