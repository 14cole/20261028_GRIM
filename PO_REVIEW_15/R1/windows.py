"""Evaluate the same Green coefficients in two overlapping windows."""
import inspect
import numpy as np


class Windows:
    def __init__(self,rings,shell,g,rows,pos,M):
        self.args=rings,shell,g,rows,pos,M
        self.mid=M//2
        self.data=None
        self.index=0

    def __getitem__(self,m):
        if self.data is None or m>=self.index+len(self.data):
            rings,shell,g,rows,pos,M=self.args
            # h uses orders |h|, |h-1| and |h+1|. A restart at h=mid
            # or mid+1 keeps one order below the current h.
            left,end=(0,self.mid+1) if self.data is None else (self.mid-1,M+2)
            self.index=left
            self.data=None
            self.data=np.empty((end-left,len(rows),len(pos[0])),complex)
            for i in range(0,len(rows),24):
                ix=rows[i:i+24]
                raw=rings(g.rho[ix,None],g.z[ix,None],*pos,shell.k,M)
                self.data[:,i:i+len(ix)]=raw.T.reshape(M+2,-1,len(pos[0]))[left:end]
        assert m>=self.index
        return self.data[m-self.index]


def install(compress):
    base=compress.Compressed
    src=inspect.getsource(base)
    src=src[:src.index('        self.G=np.empty(')]+'''
        self.G=Windows(ds.rings,shell,g,rows,pos,M)
'''
    scope={**vars(compress),'Windows':Windows}
    exec(src,scope)
    cls=scope['Compressed']
    cls.matrix=base.matrix
    compress.Compressed=cls


def verify(rings):
    """Exercise the crossover in both signs on direct near and far samples."""
    from types import SimpleNamespace as Record
    g=Record(rho=np.linspace(.02,.03,50),z=np.linspace(.2,.3,50))
    shell=Record(k=2*np.pi*1.e10/299792458)
    pos=np.vstack([np.linspace(.02,.025,11),np.linspace(.017,.289,11)])
    M=40
    W=Windows(rings,shell,g,np.arange(50),pos,M)
    ref=rings(g.rho[:,None],g.z[:,None],*pos,shell.k,M).T.reshape(M+2,50,11)
    error=0.
    for h in range(M+1):
        for m in [h,-h]:
            for order in [m,m-1,m+1]:
                error=max(error,np.max(abs(W[abs(order)]-ref[abs(order)])))
    error/=np.max(abs(ref))
    assert error<1.e-13
    return error
