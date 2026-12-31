"""Reverse independent quadrature on selected high-error and slowly settling pairs."""
from pathlib import Path
import sys,resource,time
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_16/R2'))
from samples import direct

def norm(a):
    return np.linalg.norm(a,axis=(-2,-1))

def classify(i):
    # Four fins. Per fin, 12 span rows of 42 patches, then 54 tip patches.
    p=((i-4176)//4)%558
    return np.select([i<4176,p>=504,p%42>=36],['wall','tip','end'],default='face')

def task(case,kind):
    m=HERE/case
    with np.load(m/(kind+'_blocks.npz')) as z:
        if kind=='self':
            i=j=np.arange(13104)
            b,h,u,v=z['terms']
        else:
            i,j=z['pairs'].T
            h,u,v=z['terms']
            with np.load(m/'base_edges.npz') as prev:
                np.testing.assert_array_equal(prev['pairs'],z['pairs'])
                b=prev['terms']
        return i,j,b,h,u,v,z['orders']

def choose(case):
    tests=[]
    for kind in ['self','edge']:
        i,j,b,h,u,v,orders=task(case,kind)
        lo,hi=[norm(q-v)/norm(v) for q in (b,h)]
        part=np.where(classify(i)==classify(j),classify(i),classify(i)+'-'+classify(j))
        mask=(i<4176)&(j>=4176)
        def add(name,m):tests.append((kind+'_'+name,int(i[m]),int(j[m]),int(m)))
        for name in np.unique(part):
            add('max_'+name,np.argmax(np.where(part==name,hi,-np.inf)))
        add('repeat',np.argmax(norm(v-u)/norm(v)))
        add('ratio',np.argmax(hi/lo))
        add('order',np.argmax(orders[:,1]))
        if mask.any():add('junction_repeat',np.argmax(np.where(mask,norm(v-u)/norm(v),-1)))
    return tests

def solve(case,work):
    start,clock=time.process_time(),time.perf_counter()
    with np.load(HERE/case/'mesh.npz') as z:
        t,k=z['t'],z['k'].item()
    # A non-axis-aligned, proper, orthonormal rotation and a translation
    # to the local origin. Reverse the panel order and change the corners.
    rot=np.array([[1.,2.,2.],[2.,1.,-2.],[-2.,2.,-1.]])/3
    np.testing.assert_allclose(rot@rot.T,np.eye(3),atol=1.e-15)
    np.testing.assert_allclose(np.linalg.det(rot),1.)
    cases=choose(case)
    blocks=[]
    cached={}
    for name,i,j,_ in cases:
        if (i,j) not in cached:
            x,y=t[j],t[i]
            if i==j:
                pair=np.stack([x[::-1],y[::-1]])
                u=v=np.arange(2,-1,-1)
                count,order=3,240
            else:
                # Reverse the common direction used by the radial-moment pass.
                sx,sy=np.where((x[:,None,:]==y[None,:,:]).all(2))
                assert len(sx)==2
                rest=lambda p:3-p.sum()
                p=rest(sy)
                desired=(p+np.array([-1,1]))%3
                inv=[np.where(sy==v)[0][0] for v in desired]
                u=np.r_[sx[inv],rest(sx)]
                v=np.r_[sy[inv],p]
                pair=np.stack([x[u],y[v]])
                count,order=2,144
            moved=(pair-pair[0,0])@rot
            a=direct(work,moved,k,count,order)
            cached[i,j]=a[np.argsort(u)][:,np.argsort(v)].T
        blocks.append(cached[i,j])
    elapsed=[time.process_time()-start,time.perf_counter()-clock,
             resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    names=[x[0] for x in cases]
    pairs=np.array([x[1:] for x in cases])
    np.savez_compressed(HERE/case/'stress.npz',labels=names,pairs=pairs,blocks=blocks,cost=elapsed)
    print(case,len(cached),'unique pairs',elapsed,flush=True)

if __name__=='__main__':
    for case in 'AB':solve(case,Path(sys.argv[1]))
