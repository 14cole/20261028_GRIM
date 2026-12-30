"""Connected exterior on a tapered body with a tangent ogive. SI units."""
import numpy as np

AZ=np.arange(0.,360.,5.)
EL=np.array([-60.,0.,60.])
R=.024
# each tuple: first angle, radial span, axial tip endpoints, tangential tip shift (mm)
CASES={'quad':(4,[(12+90*i,24,4,22,0) for i in range(4)]),
       'offset':(1,[(19,32,2,21,6),(158,19,10,30,-4)])}
THETA=np.pi/32
TIP_MM=3
def skin(z):
    z=np.asarray(z)
    rn=.084
    radius=(rn**2+R**2)/(2*R)
    return np.where(z<=.060,.016+.008*z/.06,
           np.where(z<.156,R, np.maximum(0., R+np.sqrt(np.maximum(0.,radius**2-(z-.156)**2))-radius)))

def profile(n):
    z=np.concatenate([np.linspace(0,.060,5*n+1), np.linspace(.060,.156,4*n+1)[1:],
                         np.linspace(.156,.24,4*n+1)[1:]])
    r=skin(z)
    r[-1]=0
    bot=np.linspace(0,.016,max(2,round(.75*n))+1)[:-1]
    return np.column_stack([np.r_[bot,r], np.r_[np.zeros_like(bot),z]])

def perimeter(n):
    return 2*(3*n+max(1,n//2))

def exterior(key,n,flip=False,*,bare=False,pad=None):
    """Return the closed exterior or just the triangular belt with open end rings."""
    global _fins
    parts,blades=CASES[key]
    nw=max(1,n//2)
    ang=np.radians([p[0] for p in blades])
    limits=np.r_[ang,ang[0]+2*np.pi]
    steps=np.diff(np.rint((limits-ang[0])*circ(n)/(2*np.pi)).astype(int))
    phis=[]
    for i,k in enumerate(steps):
        phis.extend(np.linspace(ang[i]-THETA,ang[i]+THETA,nw+1)[:-1])
        phis.extend(np.linspace(ang[i]+THETA,limits[i+1]-THETA,k-nw+1)[:-1])
    phis=np.array(phis)
    assert np.all(np.diff(phis)>0) and len(phis)==circ(n)
    rings=profile(n)
    aft=np.argmin(abs(rings[:,0]-.016)+rings[:,1])
    lo,hi=aft+n,aft+4*n
    begin,end=(0,len(rings)-1) if pad is None else (lo-pad,hi+pad)
    assert begin>=0 and end<len(rings)
    def wall(i,j):
        p=phis[i%len(phis)]
        r,z=rings[j]
        return np.array([r*np.cos(p),r*np.sin(p),z])
    faces=[]
    def panel(a,b,c,d,rev=False):
        for tri in ([[a,b,d],[b,c,d]] if flip else [[a,b,c],[a,c,d]]):
            if not any(np.array_equal(tri[j],tri[j-1]) for j in range(3)):
                faces.append(tri[::-1] if rev else tri)
    base=np.r_[0,np.cumsum(steps)[:-1]]
    for i in range(len(phis)):
        for j in range(begin,end):
            if not bare and np.any((base<=i)&(i<base+nw)) and lo<=j<hi:continue
            panel(wall(i,j),wall(i+1,j),wall(i+1,j+1),wall(i,j+1))
    nf=len(faces)
    for m,(_,span,t0,t1,shift) in enumerate([] if bare else blades):
        if key.startswith('sweep'):t0,t1=t0+float(key[5:]),t1+float(key[5:])
        dx=np.array([np.cos(ang[m]),np.sin(ang[m])])
        dy=np.array([-dx[1],dx[0]])
        count=max(2,round(span*n/12))
        def v(i,j,k):
            p=wall(base[m]+j,k)
            dest=np.r_[dx*(skin(.03)*np.cos(THETA)+span*.001)+dy*(shift+TIP_MM*(j/nw-.5))*.001,
                       .001*(t0+(t1-t0)*(k-lo)/(hi-lo))]
            return p+(dest-p)*(i/count)
        for i in range(count):
            for k in range(lo,hi):
                for j in (0,nw):
                    panel(v(i,j,k),v(i+1,j,k),v(i+1,j,k+1),v(i,j,k+1),j==nw)
            for j in range(nw):
                for k in (lo,hi):
                    panel(v(i,j,k),v(i+1,j,k),v(i+1,j+1,k),v(i,j+1,k),k==lo)
        for k in range(lo,hi):
            for j in range(nw):
                panel(v(count,j,k),v(count,j+1,k),v(count,j+1,k+1),v(count,j,k+1))
    _fins=np.arange(len(faces))>=nf
    return np.ascontiguousarray(np.round(faces,14))

def junction(t,ed):
    # Root edges have both endpoints on the taper. Derive again by edge incidence in direct.py.
    e,h=np.roll(t,1,axis=1),np.roll(t,-1,axis=1)
    def on(p):return abs(np.linalg.norm(p[:,:,:2],axis=2)-skin(p[:,:,2]))<1.e-9
    mask=_fins[:,None]&on(e)&on(h)
    xyz=np.array([sorted(map(tuple,q)) for q in np.stack([e[mask],h[mask]],axis=1).round(11)]).reshape(-1,2,3)
    order=np.lexsort(xyz.reshape(len(xyz),6).T[::-1])
    return ed[mask][order],xyz[order]

def seams(n,pad):
    return .048+pad*.012/n,.012-pad*.012/n

def circ(n):
    return 8*n
