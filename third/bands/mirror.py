"""Axis-incidence PEC fit with interior rings of displaced dipoles.
Compare a spherical surface with the actual inscribed polygon of the zero-contrast cap probe.
Adapted from ../../round/reference.py to match tangential electric field only.
"""
from radial import *
from scipy.special import roots_legendre
from draw import arc
def nodes(q,n=8,facets=1,smooth=False):
    p=np.vstack([arc(0,78,14*facets),arc(78,102,n-1)[1:],arc(102,180,14*facets)[1:]])
    if smooth:
        nn=(len(p)-1)*q
        theta=np.pi*(np.arange(nn)+.5)/nn
        return np.sin(theta),np.cos(theta),np.cos(theta),-np.sin(theta),np.full(nn,np.pi/nn)
    start=np.repeat(p[:-1],q,axis=0)
    change=np.repeat(np.diff(p,axis=0),q,axis=0)
    length=np.linalg.norm(change,axis=1)
    pts=start+change*((np.arange(len(start))%q+.5)/q)[:,None]
    return *pts.T,*(change/length[:,None]).T,length/q
def fit(x,n,q=1,facets=1,smooth=False,order=50):
    r,z,a,b,h=nodes(2*q,n,facets,smooth)
    rho,y,u,v,w=nodes(q,n,facets,smooth)
    place=1.-1.25*w/(-v*rho+u*y)
    rho=rho*place;y=y*place
    phi,wt=roots_legendre(order);phi=(phi+1)*.5;wt=wt*phi
    co,si=np.cos(np.pi*phi**2),np.sin(np.pi*phi**2)
    blocks=[]
    for s in range(0,len(r),20):
        R,Z,L,M=[vals[s:s+20,None,None] for vals in (r,z,a,b)]
        dx,dy,dz=R-rho[:,None]*co,-rho[:,None]*si,Z-y[:,None]
        d=np.sqrt(dx*dx+dy*dy+dz*dz);X,Y,T=dx/d,dy/d,dz/d
        radial=np.exp(-1j*x*d)*wt/d
        m=-1j/(x*d);f=radial*(1+m+m*m);g=radial*(1+3*m+3*m*m)
        def scatter(px,py,pz,k):
            t=(X*px+Y*py+T*pz)*g
            if k=='t':return np.sum((L*px+M*pz)*f-(L*X+M*T)*t,axis=-1)
            return np.sum(py*f-Y*t,axis=-1)
        U,V=u[:,None],v[:,None]
        t=np.hstack((scatter(U*co*co,U*co*si,V*co,'t'),scatter(si*si,-co*si,0,'t')))
        aphi=np.hstack((scatter(U*co*si,U*si*si,V*si,'p'),scatter(-si*co,co*co,0,'p')))
        blocks.append(np.stack((t,aphi)))
    m=np.concatenate(blocks,axis=1)
    rhs=-np.array([a,np.ones_like(a)])*np.exp(1j*x*z)
    w=np.sqrt(r*h)
    m=(m*w[None,:,None]).reshape(rhs.size,-1)
    rhs=(rhs*w).ravel()
    scale=np.linalg.norm(m,axis=0)
    coeff=np.linalg.lstsq(m/scale,rhs,rcond=1.e-12)[0]/scale
    resid=np.linalg.norm(m@coeff-rhs)/np.linalg.norm(rhs)
    value=.5*A*np.dot(np.exp(1j*x*y),u*coeff[:len(y)]+coeff[len(y):])
    return value,resid
if __name__=='__main__':
    for x in [CTM,CTE]:
        for smooth in [True,False]:
            for q in (1,2,3):
                value,resid=fit(x,8,q,smooth=smooth)
                exact=sphere(x)
                print(x,smooth,q,value,resid,20*np.log10(abs(value/exact)),abs(value/exact-1),flush=True)
