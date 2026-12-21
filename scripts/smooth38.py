"""Independent periodic Nyström scheme on analytic curves with log product integration.
No GHOST assembly code, impedance coupling, far-field projector or H matrices.
"""
import numpy as np
from scipy.special import hankel2,jv
from scipy.linalg import lu_factor,lu_solve
from geo38 import xy,physics
pi=np.pi

def curve(v):
    # Clockwise parameter. The left normal leaves the enclosed body.
    n=len(v)
    freq=1j*np.fft.fftfreq(n,d=1./n)[:,None]
    d,dd=[np.fft.ifft(np.fft.fft(v,axis=0)*freq**p,axis=0).real for p in [1,2]]
    speed=np.linalg.norm(d,axis=1)
    normal=np.column_stack((-d[:,1],d[:,0]))/speed[:,None]
    curvature=-np.sum(dd*normal,axis=1)/speed**2
    return v,speed,normal,curvature

def layers(X,Y,k):
    x=X[0]
    y,w,ny,curv=Y
    n=len(x)
    h=2*pi/n
    d=y[None,:,:]-x[:,None,:]
    r=np.hypot(d[:,:,0],d[:,:,1])
    diag=np.diag_indices(n)
    if X is Y:r[diag]=1.
    dot=(d*ny[None,:,:]).sum(axis=2)/r
    v=k*r
    single=-.25j*hankel2(0,v)
    double=.25j*k*hankel2(1,v)*dot
    if X is not Y:return h*single*w,h*double*w
    # Log(4 sin^2(t/2)) has coefficients -1/|m| for nonzero modes.
    diff=np.arange(n)
    mult=abs(np.fft.fftfreq(n,1/n))
    mult[0]=1.
    eig=-2*pi/mult
    eig[0]=0.
    log=np.zeros(n)
    log[1:]=np.log(4*np.sin(pi*diff[1:]/n)**2)
    weight=(np.fft.ifft(eig).real-h*log)[(diff[:,None]-diff[None,:])%n]
    # The singular kernel is defined by its smooth and log parts at coincidence.
    single[diag]=-0.25j-(np.log(.5*k*w)+np.euler_gamma)/(2*pi)
    double[diag]=-curv/(4*pi)
    v[diag]=0.
    L=-jv(0,v)/(4*pi)
    D=k*jv(1,v)*dot/(4*pi)
    return (h*single+weight*L)*w,(h*double+weight*D)*w

def evaluate(family,n,f,core,loss=0.,check=False):
    eps,mu=physics(family,core,loss)
    waves=2*pi*f*1.e9/299792458*np.sqrt(np.array(eps)*np.array(mu))
    a,b=[curve(z) for z in xy(family,n)]
    o=layers(a,a,waves[0])
    aa,ab,ba,bb=[layers(s,t,waves[1]) for s,t in [(a,a),(a,b),(b,a),(b,b)]]
    ii=layers(b,b,waves[2])
    t=np.deg2rad(np.arange(361))
    look=np.stack((np.cos(t),np.sin(t)))
    inc=np.exp(1j*waves[0]*(a[0]@look))
    incdn=1j*waves[0]*(a[2]@look)*inc
    out=[]
    evidence=[]
    # Cauchy data u and q=(1/beta)du/dn, normals point out of the enclosed volume.
    for beta in (eps,mu):
        I=np.eye(n)*.5
        O=np.zeros_like(I)
        M=np.block([[I-o[1],o[0],O,O],
                    [I+aa[1],-beta[1]*aa[0],-ab[1],beta[1]*ab[0]],
                    [ba[1],-beta[1]*ba[0],I-bb[1],beta[1]*bb[0]],
                    [O,O,I+ii[1],-beta[2]*ii[0]]])
        rhs=np.zeros((4*n,len(t)),complex)
        rhs[:n]=inc
        sol=lu_solve(lu_factor(M),rhs)
        u,q,ui,qi=np.split(sol,4)
        ds=a[1]*2*pi/n
        field=np.sum((inc*q-incdn*u)*ds[:,None],axis=0)
        out.append(field)
        if check:
            # Net outward flux of the total field should be dissipative or zero.
            # With exp(+i omega t), outgoing waves have negative Im(conj(u) q).
            total=np.imag(ds@(u.conj()*q))
            inward=np.imag((b[1]*2*pi/n)@(ui.conj()*qi))
            common=np.maximum(np.linalg.norm(u,axis=0)*np.linalg.norm(q,axis=0)*ds.max(),1.e-30)
            rr=rhs-M@sol
            err=abs(rr).max()/(np.linalg.norm(M,np.inf)*abs(sol).max()+1.)
            evidence.append(dict(residual=float(err),core_flux=float(abs(inward/common).max()),
                                 absorption_min=float((total/common).min()),absorption_max=float((total/common).max())))
            if check=='physics':
                # Index rows by receiver, columns by incidence. Exclude repeated 360 deg sample.
                us=u-inc
                qs=q-incdn
                far=inc.T@(ds[:,None]*qs)-incdn.T@(ds[:,None]*us)
                rad=np.mean(abs(far[:-1,:])**2,axis=0)/4
                flux=-np.imag(ds@(us.conj()*qs))
                evidence[-1].update(
                    reciprocity=float(abs(far-far.T).max()/abs(far).max()),
                    net_flux=float(abs(flux-rad).max()/abs(rad).max()),
                    incident_check=float(abs(far.diagonal()-field).max()/abs(field).max()))
    return np.column_stack(out),evidence
