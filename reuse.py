"""Explore precomputing actions of small factors as a preconditioner only."""
import numpy as np
from scipy.linalg.lapack import zgetri,zgetri_lwork
from time import perf_counter as now
from unittest.mock import patch
def relative(a,b):
    return float(np.linalg.norm(a-b)/max(1.e-300,np.linalg.norm(b)))
class Responses:
    def __init__(self,sys):
        self.root=sys.root
        self.calls=[]
        self.original=sys.root.solve
        self.blocks={}
        self.sizes=[]
        def build(node):
            node.checkpoint()
            if node.lu is not None:
                lu,piv=node.lu
                work,err=zgetri_lwork(lu.shape[0])
                if err:raise ArithmeticError('GETRI workspace')
                # Do not consume the original factors. They remain the control.
                inv,err=zgetri(lu,piv,lwork=int(work.real),overwrite_lu=False)
                if err or not np.isfinite(inv).all():raise ArithmeticError('GETRI')
                assert not np.shares_memory(inv,lu)
                self.blocks[node]=inv
                self.sizes.append(len(inv))
            if not node.leaf:
                build(node.left)
                build(node.right)
        t=now()
        build(sys.root)
        self.info=dict(blocks=self.sizes,extra_bytes=sum(x.nbytes for x in self.blocks.values()),
                       base_bytes=sys.evidence['bytes'],build=now()-t)
    def forward(self,node,b,out):
        node.checkpoint()
        if node.leaf:
            out[:]=self.blocks[node]@b
            return
        n=node.left.n
        y,z=out[:n],out[n:]
        self.forward(node.left,b[:n],y)
        self.forward(node.right,b[n:],z)
        if node.lu is None:return
        w=self.blocks[node]@np.vstack((node.v12@z,node.v21@y))
        cut=node.e1.shape[1]
        y-=node.e1@w[:cut]
        z-=node.e2@w[cut:]
    def solve(self,b,trans=0):
        if trans:return self.original(b,trans)
        out=np.empty(b.shape,dtype=complex,order='F')
        self.forward(self.root,b,out)
        return out
    def invoke(self,b,trans=0):
        self.calls.append([int(trans),int(b.shape[1])])
        return self.solve(b,trans)
    def test(self,sys,b,seed):
        assert sys.root is self.root
        details=[]
        for width in (2,24,180,256):
            rhs=np.ascontiguousarray(b[:,:width][sys.permutation])
            x=self.original(rhs)
            y=self.solve(rhs)
            t=[[],[]]
            for rep in range(6):
                for k in ((0,1) if (rep+seed)%2==0 else (1,0)):
                    fn=(self.original,self.solve)[k]
                    start=now()
                    z=fn(rhs)
                    t[k].append(now()-start)
                    del z
            details.append(dict(width=width,base=t[0],trial=t[1],error=relative(y,x)))
        self.info.update(times=details)
