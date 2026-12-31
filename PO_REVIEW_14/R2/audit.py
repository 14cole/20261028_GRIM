"""Test the restricted vector field against a direct affine transformation."""
from pathlib import Path
import numpy as np
import pandas as pd
from restrict import restriction
HERE=Path(__file__).resolve().parent

def area(v):
    a,b,c=np.moveaxis(v,1,0)
    return np.linalg.norm(np.cross(b-a,c-a),axis=1)

def rwg(triangle,flux,x):
    numer=np.sum(flux[:,:,None]*(x[:,None,:]-triangle),axis=1)
    return numer/area(triangle)[:,None]

def check_flux(q,points,ratio):
    """Randomize signed exterior fluxes independently on every patch.

    Check all four combinations of basis and surface. Compare to the
    parent RWG field mapped directly, without using any child edge fluxes.
    The affine map is local to each child and preserves integrated flux.
    """
    n=len(q)
    rng=np.random.default_rng(80123)
    # Synthetic edge IDs for a disjoint copy of each quadrilateral.
    # Adjacent children in a patch share an oppositely signed edge.
    inner=np.arange(1,4*n+1).reshape(n,4)*rng.choice([-1,1],(n,4))
    boundary=np.arange(4*n+1,8*n+1).reshape(n,4)*rng.choice([-1,1],(n,4))
    e=np.stack([-np.roll(inner,-1,axis=1),inner,boundary],axis=2)
    xi=rng.random((n,3));xi/=xi.sum(1)[:,None]
    x=rng.standard_normal(8*n)
    rows=[]
    for j,first in enumerate('TF'):
        P=restriction(e.reshape(-1,3),len(x),None,np.ones(4*n,bool),ratio,j)
        y=P@x
        child=y[np.abs(e)-1]*np.sign(e)
        base=x[abs(inner[:,j])-1]*np.sign(inner[:,j])
        f=x[abs(boundary)-1]*np.sign(boundary)
        for a,second in enumerate('TF'):
            worst=0.
            for k,diag in [(j,base),(j+2,-base)]:
                tri=q[:,[k,(k+1)%4,(k+2)%4]]
                parent=np.stack([f[:,(k+1)%4],diag,f[:,k]],axis=1)
                for v in [k,(k+1)%4]:
                    def chart(mid):
                        return np.stack([q[:,v],q[:,(v+1)%4],mid],axis=1)
                    c=chart(points[j])
                    d=chart(points[a])
                    z=rwg(tri,parent,(c*xi[:,:,None]).sum(1))
                    R=c[:,1:]-c[:,:1]
                    local=np.linalg.solve(R@R.transpose(0,2,1),R@z[:,:,None])
                    mapped=((d[:,1:]-d[:,:1]).transpose(0,2,1)@local)[:,:,0]
                    expected=mapped*(area(c)/area(d))[:,None]
                    got=rwg(d,child[:,v],(d*xi[:,:,None]).sum(1))
                    worst=max(worst,float(np.max(abs(got-expected))/np.max(abs(expected))))
            assert worst<1.e-10
            rows.append([first,second,n,4*n,worst])
    return pd.DataFrame(rows,columns=['basis','surface','patches','points','max_relative_component'])

def geometry(s,case):
    q=s['sides'];p=s['points'];r=s['ratio']
    a,b,c,d=np.moveaxis(q,1,0)
    assert (r>.1).all() and (r<.9).all()
    np.testing.assert_allclose(p[0],a+r[0,:,None]*(c-a),rtol=0,atol=2.e-16)
    np.testing.assert_allclose(p[1],b+r[1,:,None]*(d-b),rtol=0,atol=2.e-16)
    gap=p[1]-p[0]
    for v in [c-a,d-b]:
        assert abs((gap*v).sum(1)).max()<1e-17
    # Check both surfaces against the two earlier physical triangulations.
    if case=='A':
        src=HERE.parents[1]/'PO_REVIEW_9/R2'
        with np.load(src/'surfaces.npz') as old:
            for name,tri in [('s3_std',[[0,1,2],[0,2,3]]),('s3_reverse',[[1,2,3],[1,3,0]])]:
                u=old[name][-2*len(q):].reshape(-1,2,3,3)
                t=q[:,tri]
                # Allow swapped triangles and cyclic vertex permutations.
                same=np.minimum.reduce([np.max(abs(t-np.roll(u,k,axis=2)),axis=(2,3)) for k in range(3)])
                swap=np.minimum.reduce([np.max(abs(t-np.roll(u[:,::-1],k,axis=2)),axis=(2,3)) for k in range(3)])
                assert np.minimum(same.max(1),swap.max(1)).max()<1.e-14
    out=pd.DataFrame(dict(cell=np.arange(len(q)),T_mm=np.linalg.norm(c-a,axis=1)*1e3,
                         F_mm=np.linalg.norm(d-b,axis=1)*1e3,gap_um=np.linalg.norm(gap,axis=1)*1e6,
                         T_fraction=r[0],F_fraction=r[1]))
    return out,check_flux(q,p,r)
