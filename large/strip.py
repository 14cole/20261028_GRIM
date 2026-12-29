from pathlib import Path
import sys
import numpy as np
from scipy.special import j0,hankel2
from scipy.linalg import solve
here=Path(__file__).resolve().parent
C=299792458.
A=np.array([0.,.01,.1,.25,.5,1.,2.,3.,5.,10.,15.,30.,45.,60.,75.,85.,88.,89.,89.5,89.9,89.99,90.,179.5,180.])
def ref(L,n):
    k=2*np.pi
    h=n//2
    assert n==h*2
    t=(np.arange(h)+.5)*np.pi/n
    x=.5*L*np.cos(t)
    s=n*np.fft.irfft(np.r_[0.,1/np.arange(1,n),0.],n=2*n)
    b=np.exp(1j*k*x[:,None]*np.cos(np.deg2rad(A)))
    E=np.empty((h,h),complex)
    O=np.empty_like(E)
    j=np.arange(h)
    for u in range(0,h,96):
        i=np.arange(u,min(u+96,h))[:,None]
        blocks=[]
        for v,y in [(j,x),(n-1-j,-x)]:
            d=np.abs(x[i]-y)
            a=k*np.where(d==0,1.,d)
            log=-np.log(2)-s[i-v]-s[i+v+1]
            kernel=-.25j*hankel2(0,a)+j0(a)*(np.log(2*a/(k*L))-log)/(2*np.pi)
            blocks.append(np.where(d==0,-.25j-(np.log(k*L/4)+np.euler_gamma+log)/(2*np.pi),kernel))
        E[u:u+len(i)],O[u:u+len(i)]=blocks[0]+blocks[1],blocks[0]-blocks[1]
    return -2*sum(np.sum(v*solve(m,v,assume_a='gen'),axis=0) for m,v in [(E,b.real),(O,1j*b.imag)])
def control():
    L=1.e-7
    print('capacity',max(abs(1+ref(L,64)*(-.25j-(np.log(2*np.pi*L/8)+np.euler_gamma)/(2*np.pi)))))
    sys.path.insert(0,str(here.parent/'plane'))
    from reference import pec
    for L in [1,4,10]:
        a=ref(L,160)
        b=pec(1,L*C/1e9,A,160)
        print(L,max(abs(a-b))/max(abs(a)),abs(a[4]-a[-2])/abs(a[4]))
def run(L,density,units):
    from ghost_backend.twod import solver
    from ghost_backend.execution.options import execution_scope
    x=L*C/2e9/(.0254 if units=='inches' else 1.)
    g=dict(segments=[dict(name='foil',seg_type=2,properties=['2',str(-density),'0','0','0'],
        point_pairs=[dict(x1=-x,y1=0,x2=x,y2=0)])],ibcs=[],dielectrics=[])
    with execution_scope(dict(basis_order=1,mesh_strategy='global',factorization='compressed',
        assembly_threads=1,blas_threads=1),limit_blas=True):
        r=solver.solve_monostatic_rcs_2d_single_polarization(g,[1.],A.tolist(),'HH',geometry_units=units,max_panels=20000)
    m=r['metadata']
    print('metadata',L,density,units,m['panel_count'],m.get('solver_method'),[str(v.get('compressed',{}))[:200] for v in m.get('compressed_factors',[])],flush=True)
    return np.array([complex(z['rcs_amp_real'],z['rcs_amp_imag']) for z in r['samples']])
if __name__=='__main__':
    if sys.argv[1]=='control':control()
    else:
        name,L,N,*rest=sys.argv[1:]
        L,N=int(L),int(N)
        result=ref(L,N*L) if name=='ref' else run(L,N,name)
        np.save(here/f'{name}{L}_{N}.npy',result)
        print(name,L,N,abs(result[[0,4,21]]),flush=True)
