"""Transient H² representation of existing low-rank lists. Research only."""
import numpy as np
import scipy.linalg as la
from collections import defaultdict
from time import perf_counter as timer

def orth(a,tol):
    if min(a.shape)==0:return np.zeros((a.shape[0],0),complex)
    u,s,_=la.svd(a,full_matrices=False,check_finite=True)
    energy=np.cumsum(s[::-1]**2)[::-1]
    k=np.count_nonzero(energy>energy[0]*(tol**2))
    return np.ascontiguousarray(u[:,:k])
def weight(own,other):
    # A = own other*. QR of the other factor preserves left singular data.
    R=la.qr(other,mode='r',check_finite=False)[0][:min(other.shape)]
    z=own@R.conj().T
    a=la.norm(z)
    return z/a if a else z

class Basis:
    def __init__(self,t,own,tol):
        Q={}
        records=[]
        # Keep expanded bases only while forming the coupling matrices.
        def visit(k,incoming):
            a,b=int(t.start[k]),int(t.stop[k])
            data=list(incoming)+own.get(k,[])
            if t.leaf(k):
                lift=None
                samples=data
                children=None
            else:
                l,r=int(t.left[k]),int(t.right[k])
                cut=int(t.stop[l])-a
                L=visit(l,[x[:cut] for x in data])
                R=visit(r,[x[cut:] for x in data])
                lift=(L,R)
                samples=[np.vstack((L.conj().T@z[:cut],R.conj().T@z[cut:])) for z in data]
                children=(l,r,L.shape[1])
            if not samples:return np.empty((b-a,0),complex)
            q=orth(np.hstack(samples),tol)
            if lift is None:
                full=q
            else:
                m=L.shape[1]
                full=np.vstack((L@q[:m],R@q[m:]))
            if k in own:Q[k]=full
            records.append((k,a,b,children,q))
            return full
        visit(0,[])
        self.Q=Q
        self.records=records
        self.leaf=sum(q.nbytes for _,_,_,ch,q in records if ch is None)
        self.transfer=sum(q.nbytes for _,_,_,ch,q in records if ch is not None)
        self.ranks=[q.shape[1] for _,_,_,_,q in records]
    def project(self,x):
        z={}
        for k,a,b,ch,q in self.records:
            p=x[a:b] if ch is None else np.vstack((z[ch[0]],z[ch[1]]))
            z[k]=q.conj().T@p
        return z
    def expand(self,z,out):
        for k,a,b,ch,q in reversed(self.records):
            if k not in z:continue
            y=q@z.pop(k)
            if ch is None:
                out[a:b]+=y
            else:
                l,r,m=ch
                for i,v in ((l,y[:m]),(r,y[m:])):
                    if i in z:z[i]+=v
                    else:z[i]=v

class Nested:
    def __init__(self,op,tol=2e-14):
        start=timer()
        self.n=op.n
        self.order=op.order
        self.dense=op.near+op.dense_far
        t=op.tree
        ids={(int(a),int(b)):i for i,(a,b) in enumerate(zip(t.start,t.stop))}
        left,right=defaultdict(list),defaultdict(list)
        blocks=[]
        for r in op.far:
            u=r.u
            v=r.v.conj().T
            left[r.row].append(weight(u,v))
            for span,j,h in zip(r.ranges,r.offsets,r.offsets[1:]):
                k=ids[span]
                z=v[j:h]
                right[k].append(weight(z,u))
                blocks.append((r.row,k,u,z))
        self.L=Basis(t,left,tol)
        self.R=Basis(t,right,tol)
        self.edges=[]
        for a,b,u,v in blocks:
            x=self.L.Q[a].conj().T@u
            y=self.R.Q[b].conj().T@v
            self.edges.append((a,b,x@y.conj().T))
        del self.L.Q,self.R.Q
        self.build=timer()-start
        near=sum(r.u.nbytes for r in op.near)
        dense=sum(r.u.nbytes for r in op.dense_far)
        far=sum(r.u.nbytes+r.v.nbytes for r in op.far)
        coupling=sum(c.nbytes for _,_,c in self.edges)
        leaf=self.L.leaf+self.R.leaf
        transfer=self.L.transfer+self.R.transfer
        self.info=dict(n=self.n,build=self.build,near=near,dense_far=dense,
                existing_far=far,leaf=leaf,transfer=transfer,coupling=coupling,
                existing=near+dense+far,nested=near+dense+leaf+transfer+coupling,
                lists=len(op.far),pairs=len(blocks),list_ranks=[r.rank for r in op.far],
                left_ranks=self.L.ranks,right_ranks=self.R.ranks)
        self.calls=[]
    def apply(self,x,trans=0):
        x=np.asarray(x)
        vector=x.ndim==1
        if vector:x=x[:,None]
        assert trans in (0,1,2) and x.ndim==2 and len(x)==self.n
        if trans==1:x=x.conj()
        x=np.ascontiguousarray(x[self.order],dtype=complex)
        y=np.zeros_like(x)
        source,target=(self.R,self.L) if not trans else (self.L,self.R)
        p=source.project(x)
        z={}
        for a,b,c in self.edges:
            if trans:a,b,c=b,a,c.conj().T
            v=c@p[b]
            if a in z:z[a]+=v
            else:z[a]=v
        target.expand(z,y)
        for row in self.dense:
            sl=slice(row.start,row.stop)
            if not trans:y[sl]+=row.u@x[row.columns]
            else:y[row.columns]+=row.u.conj().T@x[sl]
        out=np.empty_like(y)
        out[self.order]=y.conj() if trans==1 else y
        return out[:,0] if vector else out
    def product(self,x,trans=0):
        self.calls.append([int(trans),int(1 if x.ndim==1 else x.shape[1])])
        return self.apply(x,trans)
