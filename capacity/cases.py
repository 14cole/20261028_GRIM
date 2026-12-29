"""BoR size previews and the bounded live test are intentionally separate."""
import numpy as np
from scipy.special import spherical_jn,spherical_yn

C=299792458.
ANGLES=np.arange(0,180.01,.5)
RADIUS=.05
KA=6.
F=KA*C/(2*np.pi*RADIUS)*1e-9
CAP_GIB=12.
LIVE_GIB=3.
MIB=2**20


def pec(x,nmax):
    n=np.arange(1,nmax+1)
    j=spherical_jn(n,x)
    gj=j+x*spherical_jn(n,x,derivative=True)
    h=j-1j*spherical_yn(n,x)
    gh=gj-1j*(spherical_yn(n,x)+x*spherical_yn(n,x,derivative=True))
    return .5j/x * np.sum((-1.)**n*(2*n+1)*(gj/gh-j/h))


def reference():
    assert abs(pec(KA,32)/pec(KA,20)-1)<1e-10
    # Low frequency metal sphere. Leading amplitude is 1.5 a (ka)^2.
    for x in (.02,.01,.005):
        assert abs(pec(x,10)/(1.5*x*x)-1)<.001
    return RADIUS*pec(KA,32)


def snapshot(kind='sphere',radius=RADIUS,chords=64):
    geo=dict(segments=[],ibcs=[],dielectrics=[])
    if kind in ('dielectric','coated'):
        geo['dielectrics']=[['1','4','-0.1','1','0']]
    def add(points,t):
        pairs=[dict(x1=a,y1=b,x2=c,y2=d) for (a,b),(c,d) in zip(points,points[1:])]
        geo['segments'].append(dict(name='m'+str(t),properties=list(map(str,[t,0,0,int(t!=2),0])),
                                    seg_type=t,point_pairs=pairs))
    if kind=='sphere':
        p=np.pi*np.arange(chords+1)/chords
        pts=np.column_stack((np.sin(p),np.cos(p)))*radius
        pts[-1,0]=0
        add(pts,2)
    else:
        pts=radius*np.array([[0,1],[1,1],[1,-1],[0,-1]])
        add(pts,2 if kind=='pec' else 3)
        if kind=='coated':
            add(.9*pts,4)
    return geo


def small_workspace():
    # Prototype changes in this process only.
    from ghost_backend.bor import streaming,solver,kernels
    streaming.BOR_STREAM_TILE_BUDGET_GB=.064
    solver.ANGULAR_CACHE_BUDGET_BYTES=16*MIB
    solver.NEAR_BATCH_KERNEL_BYTES=8_000_000
    kernels.NEAR_KERNEL_WORK_BYTES=8_000_000
