"""Select panel pairs geometrically and audit their nine local coefficients."""
from pathlib import Path
import ctypes as ct
import subprocess
import sys
import numpy as np
from scipy.spatial import cKDTree
HERE=Path(__file__).resolve().parent

def choose(t):
    # Choose all candidate pairs using a sector interior to the first
    # quarter. Only use this quarter for the first panel, as in orbit.cpp.
    c=t.mean(1)
    radius=np.linalg.norm(t-c[:,None],axis=-1).max(1)
    edge=np.linalg.norm(t-np.roll(t,1,axis=1),axis=2)
    aspect=edge.max(1)**2/np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=-1)
    angle=np.degrees(np.arctan2(t[:,:,1],t[:,:,0]))
    anchor=np.where(((angle>=0)&(angle<=45)).all(1))[0]
    candidates=cKDTree(c).query_ball_point(c[anchor],5.4*radius.max(),return_sorted=True)
    i=np.repeat(anchor,[len(x) for x in candidates])
    j=np.concatenate(candidates)
    # Avoid duplicates within one region. Keep the wall first for
    # cross-region pairs. The final four entries straddle both cutoffs.
    inside=i<=j
    i,j=i[inside],j[inside]
    ratio=np.linalg.norm(c[i]-c[j],axis=-1)/(radius[i]+radius[j])
    inside=ratio<=2.7
    i,j,ratio=i[inside],j[inside],ratio[inside]
    shared=np.zeros(len(i),dtype=int)
    _,index=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
    index=index.reshape(-1,3)
    for a in range(3):
        for b in range(3):shared+=index[i,a]==index[j,b]
    assert (ratio[shared>0]<1.15).all()
    stretch=np.maximum(aspect[i],aspect[j])
    zone=(i>=4176).astype(int)+(j>=4176)
    selected={}
    def store(key,jj):
        selected[key]=(i[jj],j[jj],shared[jj],ratio[jj],stretch[jj])
    for k,where in enumerate(['wall','mixed','arm']):
        for typ,mask in [('self',shared==3),('edge',shared==2),('vertex',shared==1),
                         ('close',(shared==0)&(ratio<1.15)),
                         ('near',(ratio>=1.15)&(ratio<2.6)),('far',ratio>=2.6)]:
            if where=='mixed' and typ=='self':continue
            ids=np.where((zone==k)&mask)[0]
            assert len(ids)>1,(where,typ)
            order=ids[np.lexsort((j[ids],i[ids],ratio[ids],stretch[ids]))]
            store(where+'_'+typ+'_median',order[len(order)//2])
            store(where+'_'+typ+'_thin',order[-1])
    for cut,name in [(1.15,'subtract'),(2.6,'product')]:
        store(name+'_below',np.argmin(np.where(ratio<cut,cut-ratio,np.inf)))
        store(name+'_above',np.argmin(np.where(ratio>=cut,ratio-cut,np.inf)))
    return selected

def orbit(work,t,k,q):
    fn=ct.CDLL(str(work/'orbit.so')).orbit
    P,I,D=ct.c_void_p,ct.c_int,ct.c_double
    fn.argtypes=[P,I,I,P,P,I,P,I,P,I,D,P,P,I];fn.restype=None
    z=np.zeros((6,6),complex)
    ed=np.arange(1,7,dtype=np.int32)
    args=[b for x in q for b in (x.ctypes.data,len(x))]
    fn(t.ctypes.data,2,6,ed.ctypes.data,*args,k,z.ctypes.data,ed.ctypes.data,6)
    np.testing.assert_allclose(z,z.T,rtol=1.e-11,atol=1.e-16)
    return z[:3,3:]

def direct(work,t,k,shared,n):
    fn=ct.CDLL(str(work/'pairs.so')).pairblock
    P,I,D=ct.c_void_p,ct.c_int,ct.c_double
    fn.argtypes=[P,P,I,D,P,P,I,P];fn.restype=None
    # Move shared vertices first, restoring the original local order
    # after evaluating the kernel. Exact vertex identity is required.
    x,y=np.where((t[0,:,None]==t[1,None]).all(2))
    assert len(x)==shared
    def reorder(first):
        return np.r_[first,np.setdiff1d(np.arange(3),first)]
    ox,oy=reorder(x),reorder(y)
    a,b=t[0,ox],t[1,oy]
    r,w=np.polynomial.legendre.leggauss(n)
    r=(1+r)/2;w=w/2
    z=np.zeros((3,3),complex)
    fn(a.ctypes.data,b.ctypes.data,shared,k,r.ctypes.data,w.ctypes.data,n,z.ctypes.data)
    return z[np.argsort(ox)][:,np.argsort(oy)]
def rel(x,y):return np.linalg.norm(x-y)/np.linalg.norm(y)
def main(work):
    subprocess.run(['g++','-O3','-march=native','-std=c++17','-fPIC','-shared',HERE/'pairs.cpp','-o',work/'pairs.so'],check=True)
    data=np.load(HERE/'mesh.npz')
    k=float(data['k']);t=data['t']
    rules=[[data[p+s] for s in ('far','near','hi')] for p in ['base_','']]
    selected=choose(t)
    results=[];orders=[]
    for key,(i,j,shared,ratio,stretch) in selected.items():
        pair=t[[i,j]]
        a,b=[orbit(work,pair,k,q) for q in rules]
        choices={0:[16,24,36,48],1:[16,24,36,48],2:[20,32,48,72,108],3:[24,48,96,144,216]}[shared]
        first=direct(work,pair,k,shared,choices[0])
        for n,m in zip(choices,choices[1:]):
            second=direct(work,pair,k,shared,m)
            gap=rel(first,second)
            if gap<1.e-8 or m==choices[-1]:break
            first=second
        print(key,shared,n,m,'%.2g %.2g %.2g'%(gap,rel(a,second),rel(b,second)),flush=True)
        results.append([a,b,first,second]);orders.append([n,m])
    np.savez_compressed(HERE/'samples.npz',labels=list(selected),pairs=list(selected.values()),
                        blocks=np.array(results),orders=orders)
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
