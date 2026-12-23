"""Locate sharp resonances as complex poles of a scalar response, from a few evaluations (barycentric rational fit, repeated)."""
import numpy as np
from series import fields
def aaa(z,f,terms):
    z,f=np.asarray(z,complex),np.asarray(f,complex);J=list(range(len(z)));s=[];R=np.full(len(z),f.mean())
    for _ in range(terms):
        j=J[int(np.argmax(abs(f[J]-R[J])))];J.remove(j);s.append(j)
        C=1/(z[J][:,None]-z[s][None,:]);A=C*(f[J][:,None]-f[s][None,:]);w=np.linalg.svd(A)[2][-1].conj()
        R=f.copy();R[J]=(C@(w*f[s]))/(C@w)
        if abs(R-f).max()<1e-12*abs(f).max():break
    m=len(w);B=np.eye(m+1,dtype=complex);B[0,0]=0;E=np.zeros((m+1,)*2,complex);E[0,1:]=w;E[1:,0]=1;E[1:,1:]=np.diag(z[s])
    import scipy.linalg as la
    p=la.eigvals(E,B);return p[np.isfinite(p)]
def poles(response,lo,hi,points=41,terms=16):
    f=np.linspace(lo,hi,points);p=aaa(f,[response(x) for x in f],terms)
    return sorted((x for x in p if lo<x.real<hi and x.imag>0 and x.imag<(hi-lo)/4),key=lambda x:x.imag)
def polish(response,p,rounds=3):
    """Refit on a window of a few widths around the pole."""
    for _ in range(rounds):
        w=max(4*p.imag,2e-9);f=p.real+w*np.linspace(-1,1,7);q=aaa(f,[response(x) for x in f],3)
        if not len(q):break
        p=min(q,key=lambda x:abs(x-p))
    return p
if __name__=='__main__':
    import sys
    from concurrent.futures import ProcessPoolExecutor
    def rod(eps,a=.1):return [dict(c=(.013,-.021),a=a,eps=eps,inside=[dict(c=(.031,-.012),a=.018,eps=1.)]),dict(c=(-.19,.06),a=.035,kind='pec')]
    def job(t):
        eps,pol,lo=t;r=lambda x:fields(rod(eps),x,[95.],pol,10)[0]
        out=[]
        for p in poles(r,lo,lo+.1)[:3]:
            q=polish(r,p);out.append((eps,pol,round(q.real,9),'Q=%.3g'%(q.real/2/abs(q.imag))))
        return out
    import multiprocessing as mp
    with ProcessPoolExecutor(4,mp.get_context('fork')) as ex:
        globals()['job']=job
        for r in ex.map(job,[(e,p,lo) for e in(20.,38.) for p in('HH','VV') for lo in(1.1,1.4,1.7)]):print(*r,sep='\n')
