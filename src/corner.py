"""Compare real quadrature blocks before timing. G=base, FAST=patched tools/GHOST."""
from ghost_backend.twod import operators as old
from ghost_backend.twod.assembly.kernels import KernelTable
import numpy as np
import hashlib, importlib.util, json, os, time, tracemalloc, sys
from pathlib import Path
s=importlib.util.spec_from_file_location("adjacent",Path(os.environ['FAST'])/'ghost_backend/twod/operators.py')
new=importlib.util.module_from_spec(s)
s.loader.exec_module(new)

def batch(n,d,spikes):
    rng=np.random.default_rng(n)
    start=np.array([[i%2,(i//2)%2] for i in range(n)],bool)
    angle=rng.uniform(-np.pi,np.pi,n)
    rot=rng.uniform(.45,3.1,n)
    if spikes:
        rot[:min(n,4)]=np.deg2rad([.01,.8,3.,180.])[:min(n,4)]
    p=rng.uniform(-1,1,(n,2))
    def side(t,active):
        q=p+np.column_stack((np.cos(t),np.sin(t)))*10**rng.uniform(-5,-1,(n,1))
        x,y=np.where(active,p,q),np.where(active,q,p)
        length=np.linalg.norm(y-x,axis=1)
        return x,y,length,(y-x)[:,::-1]*[1.,-1.]/length[:,None]
    u,v=side(angle,start[:,0:1]),side(angle+rot,start[:,1:2])
    return start,(*u[:2],*v[:2],u[2],v[2],(u if d else v)[3])

def calls(n,k,d,order,how,table,acute=True):
    a,g=batch(n,d,acute)
    def action(mod):
        return mod._integrate_linear_touching_pairs_sk_batched(None,a,k,d,order,how!=2,how!=1,table,g)
    return action

def verify():
    h=hashlib.sha256()
    calls_run=pairs=0
    for k in (12.,38.6-.45j):
        for table in (None,KernelTable(k,.21)):
            for n in (1,2,5,17,129):
                for d in (True,False):
                    for order in (6,11):
                        for how in (1,2,3):
                            fn=calls(n,k,d,order,how,table)
                            ref,got=fn(old),fn(new)
                            for x,y in zip(ref,got):
                                assert np.isfinite(x).all()
                                assert x.tobytes()==y.tobytes(),(n,k,d,order,how,np.max(abs(x-y)))
                                h.update(x.tobytes())
                            pairs+=n
                            calls_run+=1
    return dict(calls=calls_run,pairs=pairs,sha=h.hexdigest())
def bench():
    k=32.-.15j
    table=KernelTable(k,.21)
    results=[]
    for n in (1,16,128,256):
        fn=calls(n,k,True,9,3,table,False)
        peak=[]
        for mod in [old,new]:
            fn(mod)
            tracemalloc.start()
            fn(mod)
            peak.append(tracemalloc.get_traced_memory()[1])
            tracemalloc.stop()
        t=[[],[]]
        count=max(1,256//n)
        for j in range(16):
            for i in (j%2,1-j%2):
                mod=[old,new][i]
                start=time.perf_counter()
                for _ in range(count):fn(mod)
                t[i].append((time.perf_counter()-start)/count)
        results.append(dict(n=n,peak=peak,seconds=t))
    return results
if __name__=='__main__':
    op=sys.argv[1]
    result={'verify':verify,'bench':bench}[op]()
    print(str(result)[:220])
    with open('bench/corner-'+op+'.json','x') as f:json.dump(result,f)
