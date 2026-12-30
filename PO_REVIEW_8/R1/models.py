"""Frozen round examples and exact outer envelope in the meridian. Dimensions in mm."""
import numpy as np
AZ=np.arange(0.,360.,5.)
EL=np.array([0.,13.])
# lower and upper slopes in degrees, radius mismatch, axial penetration, GHz, nominal radius, tube length
CASES={
    'C30':(0.,30.,0.,2.,2.4,41.,360.),
    'X42':(0.,42.,.85,2.3,2.4,41.,360.),
    'B35':(35.,80.,-.20,0.,2.4,26.,290.),
    'F23':(0.,-23.,-1.6,0.,2.4,41.,360.),
    'C53':(0.,53.,0.,3.2,3.6,37.,320.),
    'X28':(0.,28.,.66,2.1,3.6,37.,320.),
    'B40':(40.,77.,1.,0.,3.6,22.,260.),
    'F36':(0.,-36.,-1.3,0.,3.6,37.,320.),
}
HOLD=tuple(CASES)[4:]

def outlines(lo,hi,extra,inside,f,r,L):
    """Piecewise linear radius on each solid, and its exact maximum in the overlap."""
    a,b=np.tan(np.radians([lo,hi]))
    nose=r+extra
    top=[(0.,nose/b-inside)] if hi>0 else [(0.,50.),(nose-50.*b,50.)]
    aft=[(r+36*a,-36.)] if lo else []
    end=r+36*a
    tail=[*aft,(end,-L),(0.,-L)]
    A=[(0.,0.),(r,0.),*tail]
    B=[*top,(nose,-inside),(0.,-inside)]
    if inside==0:
        union=[*top,(nose,0.),*(([(r,0.)] if extra else [])),*tail]
    else:
        assert hi>lo and inside>0
        high=nose-inside*b
        low=r+inside*a
        union=top.copy()
        if high<r:
            union.extend([(high,0.),(r,0.)])
            if nose>low:
                z=(high-r)/(b-a)
                assert -inside<z<0
                union.append((r-a*z,z))
        if nose>low:
            union.extend([(nose,-inside),(low,-inside)])
        assert high<r or nose>low
        union.extend(tail)
    return [np.array(line,dtype=float)*.001 for line in (A,B,union)]

def mesh(line,n,flip=False):
    """Polygonal rings with identical break angles, no triangles of zero area."""
    phi=np.arange(n)*2.*np.pi/n
    p=np.stack([line[:,0,None]*np.cos(phi),line[:,0,None]*np.sin(phi),
                np.broadcast_to(line[:,1,None],(len(line),n))],axis=-1)
    q=np.roll(p,-1,axis=1)
    corners=np.stack([p[:-1],q[:-1],q[1:],p[1:]],axis=2)
    if flip:corners=np.roll(corners,1,axis=2)
    t=corners[:,:,[0,1,2,0,2,3]].reshape(-1,3,3)
    t=t[np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-15]
    r,z=line.T
    volume=n*np.sin(2*np.pi/n)/6*np.sum(-np.diff(z)*(r[:-1]**2+r[:-1]*r[1:]+r[1:]**2))
    t=t[:,::-1].copy()
    np.testing.assert_allclose(np.linalg.det(t).sum()/6,volume,rtol=2e-12)
    return t
