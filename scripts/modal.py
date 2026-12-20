"""Backscatter from analytic continuity of field and normal flux in concentric magnetic media."""
import numpy as np
from scipy import special as sp
from pathlib import Path
import csv,sys
def reference(freq,cut,form):
    w=2*np.pi*freq*1e9/299792458
    media=[(1.,1.),(4.1-.13j,1.7-.03j),(24-1.2j,2.5-.08j)]
    orders=np.arange(cut+1)
    def one(pol):
        def basis(region,r,fun,der):
            e,m=media[region]
            k=np.sqrt(e*m+0j)
            arg=k*w*r
            return fun(orders,arg),der(orders,arg)*k/(e,m)[pol]
        def j(i,r):return basis(i,r,sp.jv,sp.jvp)
        def y(i,r):return basis(i,r,sp.yv,sp.yvp)
        a=.045;b=.10
        ji,di=j(1,a); yi,ei=y(1,a); jc,dc=j(2,a)
        jo,do=j(1,b); yo,eo=y(1,b)
        h,hp=basis(0,b,sp.hankel2,sp.h2vp)
        vi,wi=j(0,b)
        if form=='ratio':
            p=ei*jc-yi*dc;q=ji*dc-di*jc
            adm=(do*p+eo*q)/(jo*p+yo*q)
            co=(vi*adm-wi)/(hp-h*adm)
        else:
            z=0*vi
            M=np.transpose([[h,-jo,-yo,z],[hp,-do,-eo,z],[z,ji,yi,-jc],[z,di,ei,-dc]],(2,0,1))
            norm=np.max(abs(M),axis=1)
            c=np.linalg.solve(M/norm[:,None,:],np.array([-vi,-wi,z,z]).T[:,:,None])
            co=c[:,0,0]/norm[:,0]
        return -4j*(co[0]+2*np.sum(co[1:]*(-1.)**orders[1:]))
    return np.array([one(0),one(1)])
def assess(root):
    ref=reference(1.1,36,'matrix')
    err=max(np.max(abs(ref-reference(1.1,n,method))) for n in [28,36,48] for method in ['ratio','matrix'])
    assert err<1e-11
    rows=[]
    for d in sorted(root.glob('mag*')):
        if not d.is_dir():continue
        for p in sorted((d/'raw').glob('*.npy')):
            x=np.load(p,allow_pickle=False)
            assert x.shape==(361,2)
            v=np.max(abs((x-ref)/ref),axis=0)
            rows.append(dict(tag=p.stem,panels_per_loop=int(d.name[3:]),VV=v[0],HH=v[1],
                   db=np.max(abs(20*np.log10(abs(x/ref)))),degrees=np.max(abs(np.angle(x/ref,deg=True))),mode_check=err))
    return rows
if __name__=='__main__':
    rows=assess(Path(sys.argv[1]))
    w=csv.DictWriter(sys.stdout,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows)
