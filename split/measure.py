import numpy as np,sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/p) for p in ['plane','groove']]
import seam,fixtures
from scipy.special import roots_legendre,j1,y1
from scipy.linalg import solve
deg,circ=fixtures.load('nominal','HH','air')
seam.angles=90+deg
k=seam.k
def arc(r,a,b,n):
    t=np.linspace(a,b,n+1)
    return r/(1-((b-a)/n/2)**2/3)*np.c_[np.cos(t),np.sin(t)]
def shape(slot):
    u=np.pi/2
    h=.0203
    skin=arc(.05,u-h,u+h-2*np.pi,240)
    floor=arc(.04 if slot else .05,u+h,u-h,4)
    return np.vstack([skin,floor if slot else floor[1:-1],skin[0]])
def oracle(p,q,levels):
    # exterior double layer, independent piecewise Gauss product on adjacent faces
    rules={v:roots_legendre(v) for v in (q,q+6)}
    v=np.diff(p,axis=0)
    xy=[];weights=[];normals=[];idx=[]
    for i,(start,d) in enumerate(zip(p,v)):
        L=np.linalg.norm(d);norm=np.array([-d[1],d[0]])/L
        g=min(L/2,.024)*.25**np.arange(levels-1,-1,-1)
        b=np.unique(np.r_[0,g,np.linspace(g[-1],L-g[-1],1+int(np.ceil((L-2*g[-1])/.05))),L-g,L])
        if 0<i<239:
            b=np.array([0,L])
            x,t=rules[q]
        else:x,t=rules[q+6]
        a=(b[:-1,None]+(1+x)*np.diff(b)[:,None]/2).ravel()
        wt=(t*np.diff(b)[:,None]/2).ravel()
        xy.extend(start+a[:,None]*(d/L));weights.extend(wt);normals.extend([norm]*len(a));idx.extend([i]*len(a))
    xy,normals,weights,idx=map(np.asarray,(xy,normals,weights,idx))
    M=.5*np.eye(len(xy),dtype=complex)
    lap=np.zeros(len(xy))
    for i,d in enumerate(v):
        j=np.flatnonzero(idx==i)
        r=np.flatnonzero(idx!=i)
        dot=(xy[r]-p[i])@normals[j[0]]
        R=np.linalg.norm(xy[r,None]-xy[j],axis=2)
        lap[r]+=dot/(2*np.pi)*((1/R**2)@weights[j])
        M[np.ix_(r,j)]=-.25j*k*(j1(k*R)-1j*y1(k*R))/R*dot[:,None]*weights[j]
    M[np.diag_indices(len(xy))]-=lap+.5
    a=np.deg2rad(seam.angles)
    look=np.array([np.cos(a),np.sin(a)])
    b=np.exp(1j*k*xy@look)
    return np.sum(solve(M,-b)*weights[:,None]*b*(1j*k*(normals@look)),axis=0)
def generate(mode):
    if mode.startswith('q'):
        q=int(mode[1:])
        f=lambda p:oracle(p,q,min(12,q+4))
    else:f=lambda p:seam.ghost(p,mode,0)
    r=np.array([f(shape(slot)) for slot in [False,True]])
    np.save(here/f'{mode}.npy',r)
    a=r[1]-r[0]
    print(mode,'relative to smooth',max(abs(a-circ))/max(abs(circ)),a[3],flush=True)
if __name__=='__main__':generate(sys.argv[1])
