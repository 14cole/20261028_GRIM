"""Physical current norms for the invariant response on the actual open band."""
import numpy as np
from fields17 import R16,norm

GROUPS=['wall','wall contact','first strip','other strips','tip cap']

def parts(f):
    hit=np.isin(abs(f['ed']),abs(f['root'])).any(axis=1)
    m=f['mask']
    q=np.flatnonzero(m).reshape(4,558,4)
    assert np.all(hit[q[:,:42]].sum(axis=2)==1)
    assert hit.sum()==336 and hit[~m].sum()==168
    g=np.zeros(len(hit),int)
    g[hit&~m]=1
    g[q[:,:42]]=2
    g[q[:,42:504]]=3
    g[q[:,504:]]=4
    assert (g>1).sum()==m.sum()
    return g

def sample(v,z,f,t,area):
    # Three barycentric permutations of (2/3,1/6,1/6) integrate the
    # squared magnitude of an affine RWG current exactly on a triangle.
    c=z['carrier']
    full=.5*np.sign(c)*v[abs(c)-1]
    root=f['root']
    np.testing.assert_allclose(z['sign']*v[z['edge']],np.sign(root)*full[abs(root)-1])
    e=f['ed']
    x=full[abs(e)-1]*np.sign(e)
    center=t.mean(axis=1)
    d=t-center[:,None]
    values=np.zeros_like(t,dtype=complex)
    sites=(t+center[:,None])/2
    for i in range(3):
        values+=x[:,i,None,None]*(sites-t[:,i,None])
    # Include the signed basis denominator 2 area, the quadrature
    # weight area/3 and the current conversion to eta J.
    values/=np.sqrt(12*area)[:,None,None]*z['k']
    mass=np.sum(abs(values)**2,axis=(1,2))
    # Independently use the exact triangle second central moment.
    moment=np.sum(abs(np.sum(x[:,:,None]*d,axis=1))**2,axis=1)
    spread=abs(x.sum(axis=1))**2*np.sum(d*d,axis=(1,2))/12
    analytic=(moment+spread)/(4*area*z['k']**2)
    assert norm(mass-analytic)/norm(mass)<1.e-12
    return values,mass

def integrate(z,f):
    t=np.load(R16/'R2/mesh.npz')['t']
    area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2
    assert t.shape==(13104,3,3) and (area>0).all()
    g=parts(f)
    rows=[]
    for name in ['reciprocal','T8','T8c','T12']:
        if name=='reciprocal':v,h=z['p'],z['Hp'][1]
        else:v,h=z[name+'_sv'],z[name+'_Hv'][1]
        y,m=sample(v,z,f,t,area)
        if name=='reciprocal':p=y
        align=abs(np.vdot(p,y))/(norm(p)*norm(y))
        scale=np.sqrt(m.sum()/area.sum())
        for i,part in enumerate(GROUPS):
            u=g==i
            fraction=m[u].sum()/m.sum()
            size=area[u].sum()/area.sum()
            rows.append(dict(GHz=float(z['GHz']),source=name,part=part,triangles=u.sum(),
                area_m2=area[u].sum(),area_fraction=size,norm_squared_fraction=fraction,
                relative_density_rms=np.sqrt(fraction/size),physical_alignment=align,
                body_per_density=np.sqrt(np.mean(abs(h[:93])**2))/scale,
                fin_per_density=np.sqrt(np.mean(abs(h[93:])**2))/scale))
    return rows
