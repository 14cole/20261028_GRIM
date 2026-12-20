"""Compare the complete changed routines against a separate original module."""
from pathlib import Path
import sys, os, json, importlib.util
import numpy as np
from types import SimpleNamespace
root=Path(os.environ['G'])
sys.path.insert(0,str(root))
from ghost_backend.twod import operators as new
from ghost_backend.twod.assembly import near_research
spec=importlib.util.spec_from_file_location('ghost_backend.twod.control_ops',
    Path(os.environ['BASE'])/'ghost_backend/twod/operators.py')
old=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=old
spec.loader.exec_module(old)
rng=np.random.default_rng(2263)
report=dict(checks=0,entries=0,max_abs=0.,max_relative_block=0.,nonidentical=0)
def check(a,b):
    report['checks']+=1
    for x,y in zip(a,b):
        assert np.isfinite(x).all() and np.isfinite(y).all()
        report['entries']+=int(x.size)
        report['nonidentical']+=int(np.count_nonzero(x!=y))
        diff=abs(x-y).max(axis=(-2,-1))
        report['max_abs']=max(report['max_abs'],float(diff.max()))
        report['max_relative_block']=max(report['max_relative_block'],float((diff/np.maximum(abs(x).max(axis=(-1,-2)),1.e-200)).max()))
for scale in (1.e-7,1.,1.e3):
    for size in (1,7,19):
        shared=rng.integers(0,2,(size,2)).astype(bool)
        p=rng.normal(size=(size,2))*scale
        v1=np.stack([np.ones(size),np.zeros(size)],axis=1)*scale
        theta=rng.uniform(.45,5.8,size)
        theta[0]=.075
        v2=np.column_stack([np.cos(theta),np.sin(theta)])*scale
        def ends(v,ids):
            both=p+v
            return np.where(ids[:,None],p,both),np.where(ids[:,None],both,p)
        a,b=ends(v1,shared[:,0])
        c,d=ends(v2,shared[:,1])
        for normal in (False, True):
            nrm=b-a if normal else d-c
            nrm=np.column_stack([-nrm[:,1],nrm[:,0]])/scale
            geo=(a,b,c,d,np.linalg.norm(a-b,axis=1),np.linalg.norm(c-d,axis=1),nrm)
            p0,p1=np.vstack([a,c+3*scale]),np.vstack([b,d+3*scale])
            fixed=(p0,p1,p1-p0,np.linalg.norm(p1-p0,axis=1),np.vstack([nrm,nrm]))
            ids=np.arange(size)
            for k in (2./scale,(2.-.23j)/scale):
                for s,t in ((True,False),(False,True),(True,True)):
                    def touch(op):return op._integrate_linear_touching_pairs_sk_batched(None,shared,k,normal,7,s,t,geometry=geo)
                    def box(op):return op._integrate_linear_pairs_box_sk_batched(None,ids,ids+size,k,normal,7,s,t,prepared_geometry=fixed)
                    check(touch(old),touch(new))
                    check(box(old),box(new))
try:
    near_research.fixed(np.zeros((4,4,2)),np.zeros((3,4,2)),np.ones((4,2)))
    raise AssertionError('shape mismatch passed')
except ValueError:pass
print(json.dumps(report))
assert report['nonidentical']==0
