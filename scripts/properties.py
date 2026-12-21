"""Synthetic checks of dropped SVD directions in output-row order."""
from pathlib import Path
import json,os
import numpy as np
from ghost_backend.compressed import hmatrix as hm
from policy import install
rng=np.random.default_rng(110)
def calc(r,c):
    return rng.normal(size=(r,c))+1j*rng.normal(size=(r,c))
def main():
    base=hm.recompress
    direct=hm._compress_exact_list
    counters=install(hm,'row')
    nr=nx=0;rho=[];total=[];cost=[]
    for n,m in [(64,40),(70,180),(133,80),(260,135)]:
        for mode in ('sparse','normal','focus'):
            for trial in range(5):
                width=17
                u=np.linalg.qr(calc(m,width))[0]
                v=np.linalg.qr(calc(n,width))[0]
                if mode=='sparse':v=np.eye(n,width,dtype=complex)[rng.permutation(n)]
                if mode=='focus':
                    v[:3]*=500.
                    v=np.linalg.qr(v)[0]
                U=u*np.geomspace(1,1e-10,width)
                V=v.conj().T.copy()
                target=(U@V).T.copy()
                for tol in [1e-4,1e-6,1e-8,1e-9]:
                    for kind in (0,1):
                        if kind:
                            a,b=hm._compress_exact_list(target,np.ones(n),np.ones(m),tol)
                            x,y=direct(target,np.ones(n),np.ones(m),tol)
                            got=a@b if b is not None else a
                            nx+=1
                        else:
                            a,b=hm.recompress(U,V,tol)
                            x,y=base(U,V,tol)
                            got=(a@b).T
                            nr+=1
                        err=abs(got-target)
                        worst=np.linalg.norm(err,axis=1).max()
                        rho.append(worst/(tol/np.sqrt(n)))
                        total.append(np.linalg.norm(err)/tol)
                        cost.append(a.shape[1]-x.shape[1])
                        assert worst<=tol/np.sqrt(n)+4e-14
                        assert total[-1]<=1+4e-14/tol
                        assert b is None or a.shape[1]>=x.shape[1]
    assert hm.recompress(np.empty((17,0)),np.empty((0,5)),1e-9)[0].size==0
    data=dict(cross=nr,direct=nx,max_scaled=float(max(rho)),frobenius_ratio=float(max(total)),max_increment=max(cost),counts=counters)
    print(data);Path(os.environ['V'],'properties.json').write_text(json.dumps(data))
if __name__=='__main__':main()
