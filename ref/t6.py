"""Random overlapping spheroids in a periodic cube. Quasistatic 3D finite volume.
Each phase of each field has common complex loss angle. The cell problem is real.
Cubically averaging rotated realizations gives an isotropic trace response."""
from pathlib import Path
import json
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import cg
from scipy.spatial.transform import Rotation
AXES={'sphere':(.092,.092,.092),'flake':(.155,.155,.035),'fiber':(.21,.0525,.0525)}
def random_cell(kind,p,seed,N):
    axes=np.array(AXES[kind])
    gen=np.random.default_rng(seed)
    count=round(np.log1p(-p)/np.log1p(-np.prod(axes)*4*np.pi/3))
    xyz=((np.indices([N]*3).reshape(3,-1).T+.5)/N)
    inside=np.zeros(len(xyz),bool)
    for i in range(count):
        delta=xyz-gen.random(3)
        delta-=np.rint(delta)
        r=Rotation.random(random_state=gen).as_matrix()
        inside|=np.sum((delta@r/axes)**2,axis=1)<1.
    return inside.reshape((N,)*3)
def effective(mask,contrast):
    # Edge a joins each node i to i+1 periodically; equal half-edge resistances in series.
    ids=np.arange(mask.size).reshape(mask.shape)
    k=np.where(mask,contrast,1.)
    face=[2/(1/k+1/np.roll(k,-1,axis=a)) for a in range(3)]
    left=np.repeat(ids.ravel()[None,:],3,axis=0).ravel()
    right=np.array([np.roll(ids,-1,axis=a) for a in range(3)]).ravel()
    g=np.array(face).ravel()
    A=coo_matrix((np.r_[g,g,-g,-g],(np.r_[left,right,left,right],np.r_[left,right,right,left])),shape=(k.size,k.size)).tocsr()
    M=diags(1/A.diagonal(),format='csr')
    tensor=[]
    for a in range(3):
        rhs=face[a]-np.roll(face[a],1,axis=a)
        x,ok=cg(A,rhs.ravel(),M=M,rtol=1e-8,atol=1e-12)
        assert ok==0
        v=x.reshape(k.shape)
        flux=[face[b]*((a==b)+np.roll(v,-1,axis=b)-v) for b in range(3)]
        mean=[w.mean() for w in flux]
        # Work conjugacy and Wiener bounds.
        assert abs(sum((w*w/t).mean() for w,t in zip(flux,face))-mean[a])<1e-6
        assert 1/np.mean(1/k)-1e-6<=mean[a]<=np.mean(k)+1e-6
        tensor.append(mean)
    T=np.array(tensor)
    assert np.max(abs(T-T.T))<1e-6
    return T
def reflection(e,m,f,d):
    z=1j*np.sqrt(m/e)*np.tan(2*np.pi*f*1e9/299792458*d*.0254*np.sqrt(m*e))
    return (z-1)/(z+1)
def main():
    laminate=np.zeros((12,12,12),bool)
    laminate[:4]=True
    assert np.max(abs(effective(laminate,25)-np.diag([1/(2/3+1/75),9,9])))<1e-8
    f=np.arange(8.,12.01,.25)
    data={'f':f.tolist(),'e':str(2.1-.31j),'m':str(1.0-.12j),'d':.108,'axes':AXES,
          'comparison':'3 dB for PEC reflection, same represented fraction. Relative constituent contrasts respectively 4 and 2, 25 and 5 for epsilon and mu.','samples':[]}
    for seed,N in [(603719,18),(372567,18),(603719,32)]:
        for kind in AXES:
            for p in (.12,.32):
                mask=random_cell(kind,p,seed,N)
                for c in (4,25):
                    E=effective(mask,c)
                    U=effective(mask,np.sqrt(c))
                    e=E.trace()/3*complex(data['e'])
                    m=U.trace()/3*complex(data['m'])
                    g=reflection(e,m,f,data['d'])
                    data['samples'].append(dict(seed=seed,N=N,kind=kind,p=p,fraction=mask.mean(),contrast=c,
                        eps_multiplier=E.tolist(),mu_multiplier=U.tolist(),gamma=list(map(str,g)),db=(20*np.log10(abs(g))).tolist()))
                print(seed,N,kind,p,flush=True)
    Path('cases/t6.json').write_text(json.dumps(data,indent=1))
if __name__=='__main__':main()
