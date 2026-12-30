"""Interpolate well-separated end/band interactions in the meridian coordinate."""
from pathlib import Path
import sys
import numpy as np
from scipy.linalg import qr,solve_triangular
from scipy.sparse import csr_matrix
import direct_sector as ds

def pivots(pos,k):
    # Farthest point sampling in (rho,z). Deterministic and independent of the radar look.
    chosen=[]
    d=np.full(pos.shape[1],np.inf)
    h=pos[1].argmax()
    for _ in range(min(k,len(d))):
        chosen.append(h)
        d=np.minimum(d,((pos-pos[:,h,None])**2).sum(0))
        h=d.argmax()
    return np.array(chosen)


def row_map(g,pos,k,M):
    # Keep every point within 130 mm (axial distance) of the band and every point
    # aft of the fins. At larger separations interpolate on the actual quadrature grid.
    far=np.flatnonzero(g.z>np.max(pos[1])+.130)
    if len(far)<100:
        from scipy.sparse import eye
        return np.arange(len(g.z)),eye(len(g.z),format='csr'),0,0.
    near=np.setdiff1d(np.arange(len(g.z)),far)
    ids=pivots(pos,112)
    def samples(cols):
        return ds.rings(g.rho[far,None],g.z[far,None],*pos[:,cols],k,M).reshape(len(far),-1)
    block=samples(ids[:48])
    # Find a common meridian row basis across angular orders, including M+1.
    # A fixed random sketch keeps the pivot selection small even for a long cylinder.
    rng=np.random.default_rng(140081)
    A=block@rng.standard_normal((block.shape[1],112))
    _,r,p=qr(A.T,pivoting=True,mode='economic',check_finite=False)
    rank=int((abs(r.diagonal())>abs(r[0,0])*2.e-14).sum())
    interp=solve_triangular(r[:rank,:rank],r[:rank],check_finite=False).T[np.argsort(p)]
    # Other end/triangle point pairs check both the retained and the intervening orders.
    audit=0.
    for h in range(48,112,8):
        test=samples(ids[h:h+8])
        audit=max(audit,float(np.max(abs(interp@test[p[:rank]]-test)))/np.max(abs(test)))
    assert audit<1.e-9,(audit,rank)
    from scipy.sparse import vstack,eye,hstack
    exact=hstack([eye(len(near)),csr_matrix((len(near),rank))])
    dist=hstack([csr_matrix((len(far),len(near))),csr_matrix(interp)])
    H=vstack([exact,dist],format='csr')[np.argsort(np.r_[near,far])]
    return np.r_[near,far[p[:rank]]],H,rank,audit


class Compressed:
    audits=[]
    def __init__(self,shell,pos,M,order=5):
        self.s=shell
        g=ds.s.gauss_on_generatrix(shell.gen,order=order)
        T,D=ds.s.interp(g,shell.Nn)
        rows,H,rank,audit=row_map(g,pos,shell.k,M)
        self.audits.append([len(g.z),len(rows),rank,audit])
        print('table',self.audits[-1],flush=True)
        def scale(op,w):
            return (op.multiply(w[None,:])@H).tocsr()
        self.Tr=scale(T,g.rho*g.trho)
        self.Tz=scale(T,g.rho*g.tz)
        self.Tp=scale(T,g.rho)
        self.D=D@H
        self.T=T@H
        self.G=np.empty((M+2,len(rows),len(pos[0])),complex)
        for i in range(0,len(rows),24):
            ix=rows[i:i+24]
            self.G[:,i:i+len(ix)]=ds.rings(g.rho[ix,None],g.z[ix,None],*pos,shell.k,M).T.reshape(M+2,-1,len(pos[0]))

    def matrix(self,m,jr,jp,jz,div):
        G=self.G[abs(m)]
        gl,gr=self.G[abs(m-1)],self.G[abs(m+1)]
        gc,gs=(gl+gr)/2,(gl-gr)/(2j)
        k=self.s.k
        q=G@div/k**2
        t=self.Tr@(gc@jr+gs@jp)+self.Tz@(G@jz)-self.D@q
        p=self.Tp@(gc@jp-gs@jr)+1j*m*(self.T@q)
        return np.vstack([t,p])


def run(n,f,M,**kw):
    Compressed.audits.clear()
    ds.Table=Compressed
    ans=ds.solve(n,f,M,**kw)
    ans['audit']=np.array(Compressed.audits)
    return ans

if __name__=='__main__':
    n,f,M=map(int,sys.argv[2:5])
    data=run(n,f,M,cap2=M-8)
    np.savez_compressed(ds.HERE/f'compact_{n}_{f}.npz',**data)
