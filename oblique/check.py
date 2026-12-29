"""Independent checks and negative control of reference.py."""
from reference import *

def optical(t,er,mr,w,a,b,j,N=80):
    # Forward interference vs half-space radiated power. Full angular quadrature.
    U,V,W,Ps,Pc,ky=groove(K,t,er,mr,w,N=N,return_traces=True)
    u=U[:,2*j]*a+U[:,2*j+1]*b
    s=W[:,2*j]*a+W[:,2*j+1]*b
    q=K*w*np.cos(np.deg2rad(t))
    ext=2*np.real(np.conj(a)*ky[j]*Ps[:,j].conj()@u-1j*np.conj(b)*Pc[:,j].conj()@s)
    x,weights=sp.roots_legendre(128)
    phi=.5*np.pi*(x+1)
    ps,pc=project(-q*np.cos(phi),N)
    rad=weights@(abs(q*np.sin(phi)*(ps.T@u))**2+abs(pc.T@s)**2)/4
    return ext-rad

def checks():
    energy=[optical(t,er,mr,w,1.,.5+.3j,j) for t in (0.,45.,75.) for er,mr in
            [(1.,1.),(3.4,1.),(6.,1.6)] for w in (1.,12.) for j in (0,1,2)]
    print('Lossless extinction minus radiation, max abs',max(abs(np.array(energy))))
    assert max(abs(np.array(energy)))<1.e-9
    print('Air-filled shallow gap, normal incidence, max relative amplitude error vs flat translation limit')
    for h in (1.e-2,1.e-3,1.e-4):
        q=K
        S=groove(K,0.,1.,1.,1.,h=h,N=160)[-1]
        print(h,np.max(abs(S/(-2j*q*q*h)-np.eye(2))))
    est=[]
    for t in TILT:
        k=K*np.cos(np.deg2rad(t))
        est.extend([np.max(abs(cylinder(K,t,1,1)-cylinder(k,0.,1,1,a=4,bare=True))),
                    np.max(abs(groove(K,t,1.,1.,6.)-groove(k,0.,1.,1.,6.)))])
    print('Invisible layer vs bare inner PEC and air-filled groove vs reduced frequency, max abs',max(est))
    assert max(est)<1.e-10
    er,mr=LAYERS['resin']
    for func,args in [(groove,[6.]),(cylinder,[])]:
        S=func(K,65.,er,mr,*args)
        Q=func(K,65.,er,mr,*args,fault=True)
        gap=np.max(abs(20*np.log10(abs(S.diagonal(axis1=-2,axis2=-1)/Q.diagonal(axis1=-2,axis2=-1)))))
        print(func.__name__,'65 deg co-pol, max dB after removing coupling',gap)
        assert gap>3.
    print('Double aperture quadrature order, max abs',
          np.max(abs(groove(K,75.,er,mr,12.,N=160)-groove(K,75.,er,mr,12.,N=160,Q=1120))))

if __name__=='__main__':
    checks()
